"""The Colab environment measurement: one file per measurement session, joinable to a slice.

**Why it exists.** The measurement used to be one file, `results/colab-ortam.json`, that
every session overwrote and that named no session, boot, commit or time. A slice could not
be tied to the measurement of the runtime it ran on: the record names its sessions and
boots, and the measurement named neither. That file stays where it is as the record of the
last measurement taken under the old scheme; nothing reads it any more.

**The identity, in the record's own forms.**

- `session_id`: `<UTC start, %Y%m%dT%H%M%SZ>-<first eight characters of the boot id>`, the
  form of the driver's session id (`experiment_slices.session_id`,
  `experiment_episodes.session_id`).
- `boot_id`: the kernel's boot id in full, the form of `run_manifests.boot_id`.
- `commit`: `git rev-parse HEAD` in full, the form of `run_manifests.code_commit` and
  `experiment_slices.opened_commit`.
- `measured_at_utc`: `YYYY-MM-DD HH:MM:SS` in UTC, the form SQLite's `CURRENT_TIMESTAMP`
  gives `wall_clock_utc`.

**One file per measurement session.** `results/colab-ortam/<session_id>.json`, opened with
exclusive creation, so a file is never overwritten. A second measurement in the same boot is
a second session and a second file.

**The join.** A slice's session id names its boot (the eight characters after the dash) and
the moment its session started. Its measurement is the latest one of the same boot that
started no later than that session (`for_session`). Through the manifests the join is on the
full `boot_id`, and `commit` should equal the episodes' `code_commit`.
"""

from __future__ import annotations

import datetime
import json
import pathlib
import re
import subprocess
from typing import Any

from zihin.records import boot_id

DIRECTORY = pathlib.Path("results/colab-ortam")
SESSION_ID = re.compile(r"^(\d{8}T\d{6}Z)-([0-9a-f]{8})$")
STAMP = "%Y%m%dT%H%M%SZ"
IDENTITY_FIELDS = ("session_id", "boot_id", "commit", "measured_at_utc")


class EnvironmentRecordError(RuntimeError):
    """A measurement that cannot be identified is not written and not read."""


def session_id(started: datetime.datetime, boot: str) -> str:
    """The driver's form: the UTC start and the first eight characters of the boot id."""
    if started.tzinfo is None:
        raise EnvironmentRecordError("the session start must carry a time zone")
    return f"{started.astimezone(datetime.UTC).strftime(STAMP)}-{boot[:8]}"


def session_start(session: str) -> tuple[datetime.datetime, str]:
    """The start and the boot prefix a session id names."""
    match = SESSION_ID.match(session)
    if match is None:
        raise EnvironmentRecordError(f"not a session id of the driver's form: {session!r}")
    started = datetime.datetime.strptime(match.group(1), STAMP).replace(tzinfo=datetime.UTC)
    return started, match.group(2)


def git_head(directory: pathlib.Path | None = None) -> str:
    """`git rev-parse HEAD`, the way the runner writes `code_commit`; no fallback value."""
    try:
        done = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=directory,
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise EnvironmentRecordError(f"the commit could not be read: {error}") from error
    commit = done.stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise EnvironmentRecordError(f"git returned no commit hash: {commit!r}")
    return commit


def identity(
    boot: str | None = None,
    commit: str | None = None,
    now: datetime.datetime | None = None,
) -> dict[str, str]:
    """The four fields a measurement carries, taken once, at the start of the measurement."""
    boot = boot if boot is not None else boot_id()
    commit = commit if commit is not None else git_head()
    now = now if now is not None else datetime.datetime.now(datetime.UTC)
    return {
        "session_id": session_id(now, boot),
        "boot_id": boot,
        "commit": commit,
        "measured_at_utc": now.astimezone(datetime.UTC).strftime("%Y-%m-%d %H:%M:%S"),
    }


def _checked(report: dict[str, Any], where: str) -> dict[str, Any]:
    missing = [field for field in IDENTITY_FIELDS if not report.get(field)]
    if missing:
        raise EnvironmentRecordError(f"{where} carries no {', '.join(missing)}")
    _, prefix = session_start(report["session_id"])
    if not report["boot_id"].startswith(prefix):
        raise EnvironmentRecordError(f"{where}: the session id names another boot than boot_id")
    return report


def write(report: dict[str, Any], directory: pathlib.Path = DIRECTORY) -> pathlib.Path:
    """Writes one measurement under its session id. An existing file is never replaced."""
    _checked(report, "the measurement")
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{report['session_id']}.json"
    try:
        with path.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    except FileExistsError as error:
        raise EnvironmentRecordError(
            f"{path} exists; a measurement is never overwritten"
        ) from error
    return path


def read_all(directory: pathlib.Path = DIRECTORY) -> list[dict[str, Any]]:
    """Every measurement in the directory, oldest session first."""
    if not directory.is_dir():
        return []
    found = []
    for path in sorted(directory.glob("*.json")):
        report = json.loads(path.read_text(encoding="utf-8"))
        _checked(report, str(path))
        if path.stem != report["session_id"]:
            raise EnvironmentRecordError(f"{path} holds the measurement of {report['session_id']}")
        found.append(report)
    return sorted(found, key=lambda r: session_start(r["session_id"])[0])


def latest_for_boot(boot: str, directory: pathlib.Path = DIRECTORY) -> dict[str, Any] | None:
    """The newest measurement taken in this boot, or None."""
    same = [r for r in read_all(directory) if r["boot_id"] == boot]
    return same[-1] if same else None


def for_session(session: str, directory: pathlib.Path = DIRECTORY) -> dict[str, Any] | None:
    """The measurement a driver session ran under: same boot, started no later, the latest."""
    started, prefix = session_start(session)
    candidates = [
        r
        for r in read_all(directory)
        if r["boot_id"].startswith(prefix) and session_start(r["session_id"])[0] <= started
    ]
    return candidates[-1] if candidates else None
