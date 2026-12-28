"""Does the lock change of K-207 change an episode? The measurement behind S-85.

**What it measures.** One episode of the reference scaffold
(`SimplifiedReActCodeAgent` with appworld_agents' own instructions) on one task the
touched list already carries, against an OpenAI-compatible model server, with a fixed
seed and the declared temperature. Each run records four things: the messages sent to
the model, the text that came back, the calls the episode made to AppWorld, and
AppWorld's responses. Run `episode` from an environment built from one lock and from an
environment built from the other, at least twice each; `compare` then says whether the
two locks differ beyond what one lock differs from itself.

**The replay.** `replay` takes no model. It reads one recorded episode's AppWorld
calls from a record database, read-only, and sends them in order to a fresh world of
the same task under the current environment's lock. It is the comparison to use when
the episodes of one lock already differ from each other, and the one that reaches
AppWorld's server when a model's episode does not.

**What it does not touch.** It writes nothing to the record: `episode` never opens a
`results/*.sqlite`, `replay` opens one with `mode=ro`, neither uses the recording
agent, and both import
`zihin.api_capture` without changing it. Nothing here is on the measurement-defining
list. The model server is reached through a small relay inside this process, so what is
captured is what went over the wire, not what a library meant to send.

**What is compared, and what is not.**

- Messages: the `messages` array of every request, as JSON with sorted keys. The whole
  request body is compared the same way, and its raw bytes separately, so a client
  library that serialises differently shows up apart from a change in content.
- Text returned: `choices[*].message.content` of every response. The rest of a response
  (`id`, `created`, `system_fingerprint`, `usage`, timing statistics) is not compared:
  it is server bookkeeping, it carries a time or a counter, and the scaffold does not
  read it.
- AppWorld: method, path and data of every call, and the status and body of every
  response, as JSON with sorted keys.
- HTTP headers are not compared.

**Normalization.** None by default. `--normalize KEY` replaces the value of that JSON
key, wherever it occurs in an AppWorld request or response, with a marker before
digesting; every report lists the keys it was given, so a comparison can see which rule
it was made under.

Usage, from the environment under test:

    uv run python scripts/setup/measure_lock_effect.py episode --label new-1 --out <report.json>
    uv run python scripts/setup/measure_lock_effect.py replay --label new-r1 --out <report.json> \\
        --database <record.sqlite> --episode <episode id>
    uv run python scripts/setup/measure_lock_effect.py compare <report.json> [<report.json> ...]
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import http.server
import importlib.metadata
import importlib.util
import json
import os
import pathlib
import platform
import sqlite3
import sys
import threading
import urllib.error
import urllib.request
import warnings
from typing import Any

warnings.filterwarnings("ignore")

REPOSITORY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY / "src"))

DEFAULT_TASK = "024c982_1"
DEFAULT_URL = "http://127.0.0.1:1234/v1"
PACKAGES = (
    "aiohttp",
    "certifi",
    "dnspython",
    "filelock",
    "multidict",
    "PyJWT",
    "urllib3",
    "yarl",
    "litellm",
    "openai",
    "httpx",
    "appworld",
    "appworld_agents",
)
DIGESTS = (
    "messages",
    "request_bodies",
    "request_raw",
    "text_returned",
    "appworld_requests",
    "appworld_responses",
    "environment_io",
    "trajectory",
)
MARKER = "<normalized>"


class MeasurementError(RuntimeError):
    """A run that cannot be measured stops; it is never reported as a result."""


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256(text: str | bytes) -> str:
    data = text.encode("utf-8") if isinstance(text, str) else text
    return hashlib.sha256(data).hexdigest()


def normalized(value: Any, keys: frozenset[str]) -> Any:
    if not keys:
        return value
    if isinstance(value, dict):
        return {k: (MARKER if k in keys else normalized(v, keys)) for k, v in value.items()}
    if isinstance(value, list):
        return [normalized(v, keys) for v in value]
    return value


# --- the relay ------------------------------------------------------------------


class Relay:
    """Forwards every request to the model server and keeps both bodies."""

    def __init__(self, upstream: str) -> None:
        self.upstream = upstream.rstrip("/")
        self.exchanges: list[dict[str, Any]] = []
        self.lock = threading.Lock()
        relay = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args: Any) -> None:
                return

            def _forward(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else None
                path = self.path[len("/v1") :] if self.path.startswith("/v1") else self.path
                request = urllib.request.Request(
                    relay.upstream + path, data=body, method=self.command
                )
                for name in ("Content-Type", "Authorization", "Accept"):
                    if self.headers.get(name):
                        request.add_header(name, self.headers[name])
                try:
                    with urllib.request.urlopen(request, timeout=900) as response:
                        status, payload = response.status, response.read()
                        kind = response.headers.get("Content-Type", "application/json")
                except urllib.error.HTTPError as error:
                    status, payload = error.code, error.read()
                    kind = error.headers.get("Content-Type", "application/json")
                except OSError as error:
                    status = 502
                    payload = canonical(
                        {"error": f"relay could not reach upstream: {error}"}
                    ).encode()
                    kind = "application/json"
                with relay.lock:
                    relay.exchanges.append(
                        {
                            "method": self.command,
                            "path": path,
                            "request": body,
                            "status": status,
                            "response": payload,
                        }
                    )
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            do_GET = _forward
            do_POST = _forward

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        host, port = self.server.server_address[:2]
        return f"http://{host}:{port}/v1"

    def __enter__(self) -> Relay:
        self.thread.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=10)


# --- the episode ----------------------------------------------------------------


def _driver():
    spec = importlib.util.spec_from_file_location(
        "run_experiment_for_lock_effect", REPOSITORY / "scripts/run_experiment.py"
    )
    if spec is None or spec.loader is None:
        raise MeasurementError("scripts/run_experiment.py could not be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def versions() -> dict[str, str | None]:
    found: dict[str, str | None] = {}
    for name in PACKAGES:
        try:
            found[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            found[name] = None
    return found


def server_model(url: str, model: str) -> dict[str, Any]:
    root = url.rstrip("/").removesuffix("/v1")
    try:
        with urllib.request.urlopen(f"{root}/api/v0/models/{model}", timeout=10) as response:
            return json.load(response)
    except (OSError, ValueError) as error:
        return {"unreadable": str(error)[:200]}


def episode(options: argparse.Namespace) -> None:
    os.environ.setdefault("OPENAI_API_KEY", "lm-studio")
    from appworld.common.path_store import path_store
    from appworld_agents.code.simplified.react_code_agent import SimplifiedReActCodeAgent

    from zihin.api_capture import capturing
    from zihin.records import load_model_config

    driver = _driver()
    touched = driver.load_touched(series=()).tasks("test_normal")
    if options.task not in touched:
        raise MeasurementError(
            f"{options.task} is not a touched test_normal task; it would touch a new one"
        )
    model_config = load_model_config(REPOSITORY / "config/models.yaml")
    seed = model_config.base_seed
    temperature = model_config.temperature
    steps = driver.ceiling(driver.anchor(options.task))
    experiment = f"kilit-etkisi-{options.label}"
    outputs = pathlib.Path(path_store.experiment_outputs) / experiment
    if outputs.exists():
        raise MeasurementError(f"{outputs} exists; a label is used once")
    lock = pathlib.Path("uv.lock")
    if not lock.is_file():
        raise MeasurementError("run this from the environment's root: ./uv.lock is missing")
    keys = frozenset(options.normalize)

    with Relay(options.url) as relay:
        # The reference agent renders `base_url` as a template and requires this
        # variable even when the address has no placeholder in it. It is set in
        # this process only, to the relay.
        os.environ["MODEL_SERVER_URL"] = relay.base_url.removesuffix("/v1")
        config = {
            "model_config": {
                "name": f"openai/{options.model}",
                "base_url": relay.base_url,
                "api_key": "lm-studio",
                "temperature": temperature,
                "seed": seed,
                "max_tokens": options.max_tokens,
                "stop": ["```\n"],
                "use_cache": False,
                "retry_after_n_seconds": 5,
                "max_retries": 3,
                "cost_per_token": {
                    "input_cache_miss": 0.0,
                    "input_cache_hit": 0.0,
                    "input_cache_write": 0.0,
                    "output": 0.0,
                },
            },
            "appworld_config": {"random_seed": seed},
            "logger_config": {"color": False, "verbose": False},
            "prompt_file_path": str(
                pathlib.Path(importlib.util.find_spec("appworld_agents").origin).parent
                / "prompts/react_code_agent/instructions.txt"
            ),
            "max_prompt_length": options.max_prompt_length,
            "max_output_length": 20000,
            "max_steps": steps,
        }
        with capturing() as capture:
            agent = SimplifiedReActCodeAgent(**config)
            agent.solve_tasks(task_ids=[options.task], experiment_name=experiment)
            calls = list(capture.calls)
        exchanges = list(relay.exchanges)

    model_calls = [e for e in exchanges if e["path"].endswith("/chat/completions")]
    if not model_calls:
        raise MeasurementError("no request reached the model server")
    failed = [e for e in model_calls if e["status"] != 200]
    requests, texts, raws, usage = [], [], [], []
    for exchange in model_calls:
        raws.append(sha256(exchange["request"] or b""))
        body = json.loads(exchange["request"] or b"{}")
        requests.append(body)
        try:
            answer = json.loads(exchange["response"])
        except ValueError:
            answer = {"unparsed": exchange["response"].decode("utf-8", "replace")}
        texts.append([c.get("message", {}).get("content") for c in answer.get("choices", [])])
        usage.append(answer.get("usage"))
    appworld_requests = [
        normalized({"method": c.method, "url": c.url, "data": c.data}, keys) for c in calls
    ]
    appworld_responses = [
        normalized({"status": c.status_code, "response": c.response, "error": c.error_class}, keys)
        for c in calls
    ]
    logs = outputs / "tasks" / options.task / "logs"
    environment_io = (logs / "environment_io.md").read_text(encoding="utf-8")
    digests = {
        "messages": sha256(canonical([r.get("messages") for r in requests])),
        "request_bodies": sha256(canonical(requests)),
        "request_raw": sha256("".join(raws)),
        "text_returned": sha256(canonical(texts)),
        "appworld_requests": sha256(canonical(appworld_requests)),
        "appworld_responses": sha256(canonical(appworld_responses)),
        "environment_io": sha256(environment_io),
    }
    digests["trajectory"] = sha256(
        canonical(
            [
                digests[k]
                for k in ("messages", "text_returned", "appworld_requests", "appworld_responses")
            ]
        )
    )
    report = {
        "what": (
            "one reference-scaffold episode for the lock comparison of S-85; not a record episode"
        ),
        "label": options.label,
        "measured_at_utc": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
        "lock_sha256": sha256(lock.read_bytes()),
        "tool_sha256": sha256(pathlib.Path(__file__).read_bytes()),
        "versions": versions(),
        "python": platform.python_version(),
        "server": {
            "url": options.url,
            "model": options.model,
            "info": server_model(options.url, options.model),
        },
        "task": options.task,
        "seed": seed,
        "temperature": temperature,
        "max_steps": steps,
        "max_prompt_length": options.max_prompt_length,
        "max_tokens": options.max_tokens,
        "normalized_keys": sorted(keys),
        "counts": {
            "model_calls": len(model_calls),
            "model_calls_failed": len(failed),
            "appworld_calls": len(calls),
            "steps": agent.step_number,
        },
        "prompt_tokens": [u.get("prompt_tokens") if isinstance(u, dict) else None for u in usage],
        "digests": digests,
        "model_exchanges": [
            {"request": r, "text": t, "status": e["status"]}
            for r, t, e in zip(requests, texts, model_calls, strict=True)
        ],
        "appworld_calls": [
            dict(q, **s) for q, s in zip(appworld_requests, appworld_responses, strict=True)
        ],
    }
    out = pathlib.Path(options.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(
        f"{options.label}: lock {report['lock_sha256'][:8]}  model calls {len(model_calls)} "
        f"(failed {len(failed)})  appworld calls {len(calls)}  steps {agent.step_number}  "
        f"trajectory {digests['trajectory'][:16]}  written {out}"
    )


# --- the replay -----------------------------------------------------------------


def replay(options: argparse.Namespace) -> None:
    """Replays one recorded episode's AppWorld calls, in order, against a fresh world.

    No model takes part. The calls are read from the record read-only and sent with the
    same method, path and data; the responses are what this lock's AppWorld returns.
    """
    from appworld import AppWorld
    from appworld.common.path_store import path_store

    from zihin.api_capture import capturing
    from zihin.records import load_model_config

    database = pathlib.Path(options.database).resolve()
    if not database.is_file():
        raise MeasurementError(f"{database} does not exist")
    connection = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        row = connection.execute(
            "SELECT episode_id, run_id, task_id FROM episodes WHERE episode_id = ?",
            (options.episode,),
        ).fetchone()
        if row is None:
            raise MeasurementError(f"episode {options.episode} is not in {database}")
        actions = connection.execute(
            "SELECT a.action_id, a.app, a.api, a.http_method, a.raw_parameters, a.result_status "
            "FROM actions a JOIN steps s USING (step_id) WHERE s.episode_id = ? "
            "ORDER BY a.action_id",
            (options.episode,),
        ).fetchall()
    finally:
        connection.close()
    if not actions:
        raise MeasurementError(f"episode {options.episode} recorded no action")
    task = row["task_id"]
    if task not in _driver().load_touched(series=()).tasks("test_normal"):
        raise MeasurementError(f"{task} is not a touched test_normal task")
    seed = load_model_config(REPOSITORY / "config/models.yaml").base_seed
    experiment = f"kilit-tekrar-{options.label}"
    if (pathlib.Path(path_store.experiment_outputs) / experiment).exists():
        raise MeasurementError(f"{experiment} exists; a label is used once")
    lock = pathlib.Path("uv.lock")
    if not lock.is_file():
        raise MeasurementError("run this from the environment's root: ./uv.lock is missing")
    keys = frozenset(options.normalize)

    with AppWorld(task_id=task, experiment_name=experiment, random_seed=seed) as world:
        with capturing() as capture:
            # The record carries no access token: `Requester.prepare()` moves it into a
            # header before the call is recorded (recording_proxy, 0 of 5261 actions).
            # The run took each app's token from its own login; the replay does the
            # same with its own replayed login, and the report names the rule.
            tokens: dict[str, str] = {}
            for action in actions:
                send = getattr(world.requester, "_" + action["http_method"].lower(), None)
                if send is None:
                    raise MeasurementError(f"no requester method for {action['http_method']}")
                data = json.loads(action["raw_parameters"] or "{}")
                app, api = action["app"], action["api"]
                if app in tokens and api != "auth/token" and "access_token" not in data:
                    data["access_token"] = tokens[app]
                send(f"/{app}/{api}", data, raise_on_failure=False)
                if api == "auth/token" and capture.calls:
                    answer = capture.calls[-1].response
                    if isinstance(answer, dict) and isinstance(answer.get("access_token"), str):
                        tokens[app] = answer["access_token"]
            calls = list(capture.calls)
    if len(calls) != len(actions):
        raise MeasurementError(f"{len(actions)} actions replayed, {len(calls)} captured")
    appworld_requests = [
        normalized({"method": c.method, "url": c.url, "data": c.data}, keys) for c in calls
    ]
    appworld_responses = [
        normalized({"status": c.status_code, "response": c.response, "error": c.error_class}, keys)
        for c in calls
    ]
    agreement = [
        str(c.status_code) == str(a["result_status"]) for c, a in zip(calls, actions, strict=True)
    ]
    digests = {
        "appworld_requests": sha256(canonical(appworld_requests)),
        "appworld_responses": sha256(canonical(appworld_responses)),
    }
    digests["trajectory"] = sha256(
        canonical([digests["appworld_requests"], digests["appworld_responses"]])
    )
    report = {
        "what": (
            "a replay of one recorded episode's AppWorld calls for the lock comparison of "
            "S-85; no model, nothing written to the record"
        ),
        "label": options.label,
        "measured_at_utc": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
        "lock_sha256": sha256(lock.read_bytes()),
        "tool_sha256": sha256(pathlib.Path(__file__).read_bytes()),
        "versions": versions(),
        "python": platform.python_version(),
        "source": {
            "database": database.name,
            "episode": row["episode_id"],
            "run_id": row["run_id"],
        },
        "task": task,
        "seed": seed,
        "normalized_keys": sorted(keys),
        "request_rule": (
            "an app's access_token is taken from this replay's own auth/token response for "
            "that app and added to the app's later calls; the record carries none"
        ),
        "counts": {"actions": len(actions), "status_as_recorded": sum(agreement)},
        "digests": digests,
        "appworld_calls": [
            dict(q, **s) for q, s in zip(appworld_requests, appworld_responses, strict=True)
        ],
    }
    out = pathlib.Path(options.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(
        f"{options.label}: lock {report['lock_sha256'][:8]}  actions {len(actions)}  "
        f"status as recorded {sum(agreement)}/{len(actions)}  "
        f"responses {digests['appworld_responses'][:16]}  written {out}"
    )


# --- the comparison -------------------------------------------------------------


def first_difference(a: list[Any], b: list[Any]) -> str:
    # Not strict: a shorter list is a difference this function reports, not an error.
    for index, (x, y) in enumerate(zip(a, b, strict=False)):
        if canonical(x) != canonical(y):
            return f"element {index}"
    if len(a) != len(b):
        return f"lengths {len(a)} and {len(b)}"
    return "none"


def compare(options: argparse.Namespace) -> None:
    reports = [json.loads(pathlib.Path(p).read_text(encoding="utf-8")) for p in options.reports]
    rules = {tuple(r["normalized_keys"]) for r in reports}
    if len(rules) != 1:
        raise MeasurementError(f"the reports were made under different normalizations: {rules}")
    locks: dict[str, list[dict[str, Any]]] = {}
    for report in reports:
        locks.setdefault(report["lock_sha256"], []).append(report)
    # The digests every report carries: an episode's and a replay's are not the same set.
    names = [n for n in DIGESTS if all(n in r["digests"] for r in reports)]
    if not names:
        raise MeasurementError("the reports share no digest")
    print(
        f"reports {len(reports)}, locks {len(locks)}, normalized keys {list(rules.pop()) or 'none'}"
    )
    within_equal = True
    for lock, group in locks.items():
        labels = [r["label"] for r in group]
        print(f"lock {lock[:12]}: runs {labels}")
        for name in names:
            values = {r["digests"][name] for r in group}
            same = len(values) == 1
            if name != "request_raw" and name != "environment_io":
                within_equal &= same
            print(f"  {name:18} {'equal' if same else 'DIFFERENT'} across {len(group)} run(s)")
        if len(group) > 1:
            a, b = group[0], group[1]
            for key in ("model_exchanges", "appworld_calls"):
                if key in a and key in b:
                    print(f"  first difference in {key}: {first_difference(a[key], b[key])}")
    if len(locks) != 2:
        print("VERDICT: two locks are needed for a comparison")
        return
    (lock_a, group_a), (lock_b, group_b) = locks.items()
    between = {name: group_a[0]["digests"][name] == group_b[0]["digests"][name] for name in names}
    for name, same in between.items():
        print(f"between locks  {name:18} {'equal' if same else 'DIFFERENT'}")
    for key in ("model_exchanges", "appworld_calls"):
        if key not in group_a[0] or key not in group_b[0]:
            continue
        print(
            f"between locks  first difference in {key}: "
            f"{first_difference(group_a[0][key], group_b[0][key])}"
        )
    compared = [n for n in names if n not in ("request_raw", "environment_io")]
    if not within_equal:
        print(
            "VERDICT: runs within one lock already differ; "
            "the episode comparison cannot separate the locks"
        )
    elif all(between[n] for n in compared):
        print("VERDICT: the two locks produce the same trajectory; within each lock the runs agree")
    else:
        print("VERDICT: the two locks differ beyond what one lock differs from itself")


def parse(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("episode", help="one episode from the current environment")
    run.add_argument("--label", required=True)
    run.add_argument("--out", required=True)
    run.add_argument("--task", default=DEFAULT_TASK)
    run.add_argument("--url", default=os.environ.get("LOCK_EFFECT_URL", DEFAULT_URL))
    run.add_argument(
        "--model", default=os.environ.get("LOCK_EFFECT_MODEL", "qwen2.5-coder-1.5b-instruct")
    )
    run.add_argument("--max-tokens", type=int, default=400)
    run.add_argument("--max-prompt-length", type=int, default=24000)
    run.add_argument("--normalize", action="append", default=[], metavar="KEY")
    run.set_defaults(handler=episode)
    again = sub.add_parser("replay", help="replay one recorded episode's AppWorld calls")
    again.add_argument("--label", required=True)
    again.add_argument("--out", required=True)
    again.add_argument("--database", required=True)
    again.add_argument("--episode", type=int, required=True)
    again.add_argument("--normalize", action="append", default=[], metavar="KEY")
    again.set_defaults(handler=replay)
    both = sub.add_parser("compare", help="compare reports from both locks")
    both.add_argument("reports", nargs="+")
    both.set_defaults(handler=compare)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    options = parse(argv)
    try:
        options.handler(options)
    except MeasurementError as error:
        sys.exit(f"STOPPED: {error}")


if __name__ == "__main__":
    main()
