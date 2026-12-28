"""The Colab publish: where it lands, and what it may say (K-213).

Where it lands. A session clones `main`, and the publish used to rebuild the results
branch from the session's HEAD and push it without force. The branch an earlier
session had published to was not in that history, so the second publish could not
fast-forward. These tests run the real script against a throwaway local remote: the
branch absent, the branch at a tip the code commit does not contain (the case of the
first slice's branch), two publishes in a row, a refused push, a change outside
`results/`, and measurements on the branch that `main` does not hold yet (K-234).

What it says. The script wrote a passed-episode count and the termination counts into
the commit message of the first slice (S-90). The partial-reading rule allows two
items (K-186, K-229). The summary now comes from `scripts/publish_summary.py`, which
reads the record through an authorizer that denies every column but four.
"""

from __future__ import annotations

import hashlib
import importlib.util
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from zihin.declared import RESULT_BRANCH
from zihin.experiment import load_sets, run_identity
from zihin.records import (
    insert_episode,
    insert_run_manifest,
    insert_verifier_result,
    open_database,
)

REPOSITORY = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY / "scripts/colab_publish_results.sh"
SLUG = "owner/results"
URL = f"https://github.com/{SLUG}.git"
BRANCH = RESULT_BRANCH
SHORT = "32b"
TWO = ("tasks finished :", "episodes       :")
OUTCOME_COLUMNS = (
    ("episodes", "termination_reason"),
    ("episodes", "total_model_calls"),
    ("episodes", "input_tokens"),
    ("episodes", "output_tokens"),
)


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, REPOSITORY / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _summary():
    return _load("publish_summary", "scripts/publish_summary.py")


def _git(cwd: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=True, timeout=60
    )
    return done.stdout.strip()


def _manifest(run_id: str) -> dict:
    return {
        "run_id": run_id,
        "created_at": "uptime:1.0",
        "model_tag": "m",
        "num_ctx_requested": 32768,
        "num_ctx_effective": 32768,
        "context_verified": 1,
        "kv_cache_type": "q8_0",
        "flash_attention": 1,
        "temperature": 0.2,
        "base_seed": 123,
        "keep_alive": "5m0s",
        "no_progress_limit": 40,
        "max_output_tokens": 4000,
        "max_prompt_characters": 50000,
        "model_server_env": {"OLLAMA_CONTEXT_LENGTH": "32768"},
        "appworld_version": "0.2.0.dev0",
        "appworld_commit": "a072b7a",
        "code_commit": "deadbeef",
        "instruction_file_digest": "0" * 64,
        "os_environment": "Linux / 3.11",
        "shield_mode": "shadow",
        "shield_config_digest": "a" * 64,
    }


def _episodes(path: Path, seeds: range) -> None:
    """Scored experiment episodes carrying every outcome column, so a read would find one."""
    db = open_database(path)
    with db:
        for seed in seeds:
            run_id = run_identity("dny", "baseline", seed, "t0_1", SHORT)
            insert_run_manifest(db, **_manifest(run_id))
            episode = insert_episode(
                db,
                run_id=run_id,
                task_id="t0_1",
                split="test_normal",
                condition="baseline",
                model_ref="m",
                seed=seed,
                sequence_in_run=1,
                model_load_state="warm",
                step_ceiling=20,
                started_at="uptime:1.0",
                ended_at="uptime:2.0",
                termination_reason="agent_finished",
                total_model_calls=7,
                input_tokens=100,
                output_tokens=10,
                duration_seconds=60.0 + seed,
            )
            insert_verifier_result(db, episode_id=episode, passed=1, num_passed_tests=3)
    db.close()


@pytest.fixture
def checkout(tmp_path) -> tuple[Path, Path]:
    """A work tree with one code commit and a record, and an empty bare remote."""
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    work = tmp_path / "work"
    subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True)
    _git(work, "config", "user.email", "test@example.invalid")
    _git(work, "config", "user.name", "test")
    # The script pushes to github.com; this repository answers for that address.
    _git(work, "config", f"url.{remote}.insteadOf", URL)
    (work / ".gitignore").write_text("*.sqlite\n", encoding="utf-8")
    (work / "code.txt").write_text("code 1\n", encoding="utf-8")
    (work / "results").mkdir()
    (work / "results/kept.json").write_text("{}\n", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "code 1")
    _episodes(work / "results/zihin-3.sqlite", range(2))
    return work, remote


def _stand_in_uv(directory: Path) -> Path:
    """`uv` for the one call the script makes, run with this test's own interpreter.

    The script asks `uv run --project <its checkout> python ...` for the summary. A
    checkout under test need not hold a synced environment (the public build measures
    a fresh tree), so the call is answered here; any other form of it fails the test.
    """
    directory.mkdir(exist_ok=True)
    shim = directory / "uv"
    shim.write_text(
        "#!/bin/sh\n"
        f'[ "$1" = run ] && [ "$2" = --project ] && [ "$3" = "{REPOSITORY}" ] '
        '&& [ "$4" = python ] || { echo "unexpected uv call: $*" >&2; exit 97; }\n'
        "shift 4\n"
        f'exec "{sys.executable}" "$@"\n',
        encoding="utf-8",
    )
    shim.chmod(0o755)
    return directory


def _publish(work: Path) -> subprocess.CompletedProcess:
    shims = _stand_in_uv(work.parent / "bin")
    env = {
        **os.environ,
        "PATH": f"{shims}{os.pathsep}{os.environ.get('PATH', '')}",
        "ZIHIN_WORKDIR": str(work),
        "ZIHIN_REPO_SLUG": SLUG,
        "GITHUB_TOKEN": "not-used-by-a-local-remote",
        "GIT_TERMINAL_PROMPT": "0",
    }
    return subprocess.run(
        ["bash", str(SCRIPT), "dny"], env=env, capture_output=True, text=True, timeout=600
    )


def _tip(remote: Path) -> str | None:
    listed = _git(remote, "for-each-ref", "--format=%(objectname)", f"refs/heads/{BRANCH}")
    return listed or None


def _parents(work: Path, commit: str) -> list[str]:
    return _git(work, "rev-list", "--parents", "-n", "1", commit).split()[1:]


def _changed(work: Path, a: str, b: str) -> list[str]:
    return _git(work, "diff", "--name-only", a, b).splitlines()


# --- where a publish lands -------------------------------------------------------


def test_a_first_publish_opens_the_branch_on_the_code_commit(checkout) -> None:
    work, remote = checkout
    head = _git(work, "rev-parse", "HEAD")
    done = _publish(work)
    assert done.returncode == 0, done.stdout + done.stderr
    tip = _tip(remote)
    assert tip and _parents(work, tip) == [head]
    changed = _changed(work, head, tip)
    assert "results/zihin-3.sqlite" in changed
    assert all(path.startswith("results/") for path in changed)
    message = _git(work, "log", "-1", "--format=%B", tip)
    assert f"Koşan kod: {head}" in message
    assert all(line in message for line in TWO)
    # The code that ran stays checked out.
    assert _git(work, "rev-parse", "HEAD") == head
    assert _git(work, "symbolic-ref", "--short", "HEAD") == "main"


def test_a_publish_lands_on_a_branch_its_code_does_not_contain(checkout) -> None:
    """The first slice's case: the branch's tip was published from older code."""
    work, remote = checkout
    _git(work, "checkout", "-q", "-b", "earlier-session")
    (work / "results/earlier.json").write_text('{"session": 1}\n', encoding="utf-8")
    _git(work, "add", "-f", "results/earlier.json")
    _git(work, "commit", "-q", "-m", "an earlier publish")
    earlier = _git(work, "rev-parse", "HEAD")
    _git(work, "push", "-q", str(remote), f"HEAD:refs/heads/{BRANCH}")
    _git(work, "checkout", "-q", "main")
    (work / "code.txt").write_text("code 2\n", encoding="utf-8")
    _git(work, "commit", "-q", "-am", "code 2")
    head = _git(work, "rev-parse", "HEAD")
    assert (
        subprocess.run(["git", "merge-base", "--is-ancestor", earlier, head], cwd=work).returncode
        == 1
    )

    done = _publish(work)
    assert done.returncode == 0, done.stdout + done.stderr
    tip = _tip(remote)
    assert _parents(work, tip) == [earlier, head]
    assert all(path.startswith("results/") for path in _changed(work, head, tip))


def test_two_publishes_in_a_row_stack_and_name_the_code(checkout) -> None:
    work, remote = checkout
    head = _git(work, "rev-parse", "HEAD")
    assert _publish(work).returncode == 0
    first = _tip(remote)
    _episodes(work / "results/zihin-3.sqlite", range(2, 3))

    done = _publish(work)
    assert done.returncode == 0, done.stdout + done.stderr
    second = _tip(remote)
    assert _parents(work, second) == [first]
    assert f"Koşan kod: {head}" in _git(work, "log", "-1", "--format=%B", second)
    assert _git(work, "rev-parse", "HEAD") == head

    again = _publish(work)
    assert again.returncode == 0, again.stdout + again.stderr
    assert "nothing new to push" in again.stdout
    assert _tip(remote) == second


def test_a_refused_push_is_decided_by_the_check(checkout) -> None:
    work, remote = checkout
    hook = remote / "hooks/pre-receive"
    hook.write_text("#!/bin/sh\necho refused by the test >&2\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    done = _publish(work)
    assert done.returncode == 1
    assert "PUSH DID NOT LAND" in done.stderr
    assert _tip(remote) is None


def test_a_change_outside_results_is_not_published(checkout) -> None:
    work, remote = checkout
    (work / "code.txt").write_text("edited in the session\n", encoding="utf-8")
    _git(work, "add", "code.txt")
    done = _publish(work)
    assert done.returncode == 1
    assert "outside results/" in done.stderr
    assert "code.txt" in done.stderr
    assert _tip(remote) is None


# --- the measurements the branch already holds (K-234) ------------------------------


def _measurement(name: str) -> str:
    """Nearly the same text for every session, as the real files are."""
    same = "".join(f'  "field_{i}": "the same in every session",\n' for i in range(40))
    return f'{{\n  "session_id": "{name}",\n{same}  "end": 0\n}}\n'


def _new_session(work: Path, name: str, seeds: range, text: str | None = None) -> None:
    """A fresh checkout of the code with its own measurement and a longer record."""
    _git(work, "reset", "-q", "--hard", "HEAD")
    (work / "results/zihin-3.sqlite").unlink(missing_ok=True)
    _episodes(work / "results/zihin-3.sqlite", seeds)
    directory = work / "results/colab-ortam"
    directory.mkdir(exist_ok=True)
    (directory / f"{name}.json").write_text(text or _measurement(name), encoding="utf-8")


def _measurements_at(work: Path, commit: str) -> dict[str, str]:
    paths = _git(work, "ls-tree", "-r", "--name-only", commit, "results/colab-ortam/")
    return {Path(p).stem: _git(work, "show", f"{commit}:{p}") for p in paths.splitlines()}


SESSIONS = ("20260101T000000Z-aaaaaaaa", "20260102T000000Z-bbbbbbbb", "20260102T010000Z-bbbbbbbb")


def test_a_measurement_on_the_branch_survives_later_sessions(checkout) -> None:
    """Three sessions, none of whose measurements is on `main`: the case of slices 5 and 6."""
    work, remote = checkout
    for number, name in enumerate(SESSIONS, start=1):
        _new_session(work, name, range(number))
        done = _publish(work)
        assert done.returncode == 0, done.stdout + done.stderr
        held = _measurements_at(work, _tip(remote))
        assert held == {n: _measurement(n).strip() for n in SESSIONS[:number]}
        kept = [line for line in done.stdout.splitlines() if line.startswith("kept from")]
        assert [Path(line).stem for line in kept] == list(SESSIONS[: number - 1])
        # The session's own index and work tree hold its own measurement and nothing else.
        assert _git(work, "ls-files", "results/colab-ortam") == f"results/colab-ortam/{name}.json"
        assert _git(work, "diff", "--name-only") == ""

    tip = _tip(remote)
    again = _publish(work)
    assert again.returncode == 0, again.stdout + again.stderr
    assert "nothing new to push" in again.stdout
    assert _tip(remote) == tip


def test_a_measurement_is_kept_as_the_branch_holds_it(checkout) -> None:
    work, remote = checkout
    name = SESSIONS[0]
    _new_session(work, name, range(1))
    assert _publish(work).returncode == 0
    _new_session(work, name, range(2), text='{"session_id": "altered"}\n')
    done = _publish(work)
    assert done.returncode == 0, done.stdout + done.stderr
    assert _measurements_at(work, _tip(remote)) == {name: _measurement(name).strip()}
    assert f"the branch's is kept: results/colab-ortam/{name}.json" in done.stderr


def test_only_the_measurements_are_carried_over(checkout) -> None:
    """The rest of `results/` is still this session's: the record moves on, an old file goes."""
    work, remote = checkout
    _new_session(work, SESSIONS[0], range(1))
    (work / "results/earlier.json").write_text("{}\n", encoding="utf-8")
    assert _publish(work).returncode == 0
    _new_session(work, SESSIONS[1], range(2))
    done = _publish(work)
    assert done.returncode == 0, done.stdout + done.stderr
    tip = _tip(remote)
    at_tip = _git(work, "ls-tree", "-r", "--name-only", tip, "results/").splitlines()
    assert "results/earlier.json" not in at_tip
    assert _git(work, "rev-parse", f"{tip}:results/zihin-3.sqlite") == _git(
        work, "hash-object", "--no-filters", "results/zihin-3.sqlite"
    )


# --- the Drive link (K-216) --------------------------------------------------------


@pytest.fixture
def linked(checkout) -> tuple[Path, Path, Path]:
    """The record lives on "Drive" and the checkout links to it, as the bootstrap does."""
    work, remote = checkout
    drive = work.parent / "drive" / "zihin-3.sqlite"
    drive.parent.mkdir()
    (work / "results/zihin-3.sqlite").rename(drive)
    (work / "results/zihin-3.sqlite").symlink_to(drive)
    return work, remote, drive


def _episodes_in(path: Path) -> int:
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return connection.execute("SELECT COUNT(*) FROM episodes").fetchone()[0]
    finally:
        connection.close()


def _link_intact(work: Path, drive: Path) -> bool:
    link = work / "results/zihin-3.sqlite"
    return link.is_symlink() and link.resolve() == drive.resolve()


def test_a_publish_commits_the_bytes_and_keeps_the_link(linked) -> None:
    work, remote, drive = linked
    done = _publish(work)
    assert done.returncode == 0, done.stdout + done.stderr
    assert _link_intact(work, drive)
    mode, kind, blob = _git(work, "ls-tree", _tip(remote), "results/zihin-3.sqlite").split()[:3]
    assert (mode, kind) == ("100644", "blob")
    published = subprocess.run(
        ["git", "cat-file", "blob", blob], cwd=work, capture_output=True, check=True
    ).stdout
    assert hashlib.sha256(published).digest() == hashlib.sha256(drive.read_bytes()).digest()


def test_a_refused_push_keeps_the_link(linked) -> None:
    work, remote, drive = linked
    hook = remote / "hooks/pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    done = _publish(work)
    assert done.returncode == 1
    assert "PUSH DID NOT LAND" in done.stderr
    assert _link_intact(work, drive)


def test_an_episode_written_after_a_publish_lands_on_drive(linked) -> None:
    """What the driver does next in the same session: it writes through the link."""
    work, remote, drive = linked
    assert _publish(work).returncode == 0
    before = _episodes_in(drive)
    _episodes(work / "results/zihin-3.sqlite", range(5, 6))
    assert _episodes_in(drive) == before + 1
    assert _link_intact(work, drive)


def test_a_link_whose_target_is_gone_stops_the_publish(linked) -> None:
    work, remote, drive = linked
    drive.unlink()
    done = _publish(work)
    assert done.returncode == 1
    assert _tip(remote) is None


# --- what a publish may say ------------------------------------------------------


def test_the_script_reads_nothing_from_the_record_itself() -> None:
    code = [
        line
        for line in SCRIPT.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith("#")
    ]
    text = "\n".join(code)
    for word in (
        "SELECT",
        "sqlite3",
        "verifier_results",
        "passed",
        "termination_reason",
        "total_model_calls",
        "input_tokens",
        "output_tokens",
    ):
        assert word not in text, word
    assert 'python "$ROOT/scripts/publish_summary.py" "$PREFIX"' in text


def test_the_summary_reads_only_its_four_columns(tmp_path) -> None:
    module = _summary()
    path = tmp_path / "r.sqlite"
    _episodes(path, range(3))
    seen = []
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)

    def watching(action, table, column, database, source):
        if action == sqlite3.SQLITE_READ:
            seen.append((table, column))
        return module.guard(action, table, column, database, source)

    connection.set_authorizer(watching)
    try:
        summary = module.descriptive(connection, load_sets(), "dny", SHORT)
    finally:
        connection.close()
    assert summary["episodes"] == 3
    assert {read for read in seen if read[1]} <= module.READABLE
    lines = module.summarise(path, "dny", load_sets(), SHORT)
    assert [line[: len(label)] for line, label in zip(lines, TWO, strict=True)] == list(TWO)


def test_the_guard_denies_every_outcome_column(tmp_path) -> None:
    module = _summary()
    path = tmp_path / "r.sqlite"
    _episodes(path, range(1))
    connection = module.open_guarded(path)
    try:
        verdict = [
            ("verifier_results", row[1])
            for row in sqlite3.connect(path).execute("PRAGMA table_info(verifier_results)")
            if row[1] != "episode_id"
        ]
        assert ("verifier_results", "passed") in verdict
        for table, column in (*verdict, *OUTCOME_COLUMNS):
            with pytest.raises(sqlite3.DatabaseError, match="prohibited"):
                connection.execute(f"SELECT {column} FROM {table}").fetchall()
        with pytest.raises(sqlite3.DatabaseError, match="prohibited"):
            connection.execute("SELECT * FROM verifier_results").fetchall()
    finally:
        connection.close()


def test_the_publish_lines_are_the_partial_report(tmp_path) -> None:
    """Pinned to the report K-186's tests guard, so a publish cannot say more."""
    analysis = _load("analyze_experiment", "scripts/analyze_experiment.py")
    partial = {
        "tasks_finished": 10,
        "tasks": 104,
        "episodes": 90,
        "episodes_planned": 930,
        "mean_duration_seconds": 101.2,
    }
    pooling = {"groups": [[]], "breaks": [], "poolable": True}
    lines = _summary().lines(partial)
    assert lines == analysis.report(partial, pooling)[:2]
    for forbidden in ("pass", "call", "termination", "token", "baseline", "skills", "irrelevant"):
        assert forbidden not in "\n".join(lines).lower(), forbidden


def test_a_prefix_that_is_not_the_experiment_is_refused(tmp_path) -> None:
    module = _summary()
    path = tmp_path / "r.sqlite"
    _episodes(path, range(1))
    with pytest.raises(module.SummaryError, match="declared order"):
        module.summarise(path, "b14", load_sets(), SHORT)
