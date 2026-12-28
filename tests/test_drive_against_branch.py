"""Step E asks whether Drive holds what the results branch was published with (K-216, S-91).

The series check before it asks for the prefixes the merge left, and the experiment's
are not among them: a Drive file that had lost a written slice passed it. These tests
run the real script against a throwaway local remote. They cover the three verdicts,
the per-prefix rule, each way the branch can fail to answer, and the column the check
may read.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from zihin.declared import EXPERIMENT_CONTROL_PREFIX as CONTROL
from zihin.declared import EXPERIMENT_PREFIX as PREFIX
from zihin.declared import RESULT_BRANCH
from zihin.records import ACTIVE_SERIES

REPOSITORY = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY / "scripts/check_drive_against_branch.py"
COLAB = REPOSITORY / "scripts/colab_bootstrap.sh"
BRANCH = RESULT_BRANCH


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, REPOSITORY / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _git(cwd: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=True, timeout=60
    )
    return done.stdout.strip()


def _record(path: Path, counts: dict[str, int]) -> None:
    """A record whose episodes carry outcome columns, so a read of one would find a value."""
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    with connection:
        connection.execute(
            "CREATE TABLE episodes (episode_id INTEGER PRIMARY KEY, run_id TEXT NOT NULL, "
            "termination_reason TEXT, success INTEGER)"
        )
        # A setup run: in the record, and no business of this check.
        rows = [("bant-a_1-a_1-7b", "agent_finished", 1)]
        for prefix, number in counts.items():
            rows += [(f"{prefix}-r{i}-t_{i}-32b", "agent_finished", 1) for i in range(number)]
        connection.executemany(
            "INSERT INTO episodes (run_id, termination_reason, success) VALUES (?, ?, ?)", rows
        )
    connection.close()


class World:
    """A remote, a publisher pushing the results branch to it, and a session's checkout."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.remote = root / "remote.git"
        _git(root, "init", "-q", "--bare", str(self.remote))
        self.publisher = root / "publisher"
        self.checkout = root / "checkout"
        for repository in (self.publisher, self.checkout):
            repository.mkdir()
            _git(repository, "init", "-q")
            _git(repository, "config", "user.email", "test@example.invalid")
            _git(repository, "config", "user.name", "test")
            _git(repository, "remote", "add", "origin", str(self.remote))
        (self.checkout / "README.md").write_text("checkout\n", encoding="utf-8")
        _git(self.checkout, "add", "README.md")
        _git(self.checkout, "commit", "-q", "-m", "main")

    def publish(self, counts: dict[str, int] | None = None, raw: bytes | None = None) -> str:
        target = self.publisher / ACTIVE_SERIES
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            target.unlink()
        if raw is not None:
            target.write_bytes(raw)
        elif counts is not None:
            _record(target, counts)
        else:
            (self.publisher / "results/colab-bootstrap.json").write_text("{}\n", encoding="utf-8")
        _git(self.publisher, "add", "-A")
        _git(self.publisher, "commit", "-q", "--allow-empty", "-m", "publish")
        _git(self.publisher, "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}")
        return _git(self.publisher, "rev-parse", "HEAD")

    def check(self, drive: dict[str, int]) -> subprocess.CompletedProcess:
        database = self.root / "drive/zihin-3.sqlite"
        if database.exists():
            database.unlink()
        _record(database, drive)
        environment = {
            key: value for key, value in os.environ.items() if not key.startswith("GIT_")
        }
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--database",
                str(database),
                "--checkout",
                str(self.checkout),
                "--branch",
                BRANCH,
            ],
            capture_output=True,
            text=True,
            timeout=120,
            env=environment,
        )


@pytest.fixture
def world(tmp_path) -> World:
    return World(tmp_path)


SLICE_1 = {PREFIX: 90, CONTROL: 1}
SLICE_2 = {PREFIX: 180, CONTROL: 2}


def test_equal_counts_pass_and_say_what_was_compared_in_one_line(world):
    tip = world.publish(SLICE_1)
    done = world.check(SLICE_1)
    assert done.returncode == 0, done.stderr
    lines = done.stdout.strip().splitlines()
    assert len(lines) == 1
    assert lines[0].startswith(f"Drive record against {BRANCH}@{tip[:7]}:")
    assert f"{PREFIX} Drive 90, published 90" in lines[0]
    assert f"{CONTROL} Drive 1, published 1" in lines[0]
    assert lines[0].endswith("Equal.")


def test_the_branch_is_read_without_touching_the_working_tree(world):
    world.publish(SLICE_1)
    assert world.check(SLICE_1).returncode == 0
    assert _git(world.checkout, "status", "--porcelain") == ""
    assert not (world.checkout / "results").exists()
    assert _git(world.checkout, "branch", "--list") == "* " + _git(
        world.checkout, "branch", "--show-current"
    )


def test_drive_behind_stops_with_both_counts(world):
    world.publish({PREFIX: 90, CONTROL: 2})
    done = world.check(SLICE_1)
    assert done.returncode == 1
    assert "STOPPED:" in done.stderr
    assert f"{CONTROL} Drive 1, published 2" in done.stderr
    assert f"behind the published branch on {CONTROL}" in done.stderr


def test_an_older_drive_file_that_is_consistent_in_itself_stops(world):
    """The S-91 case. Drive holds slice 1 whole, the branch was published after slice 2.

    Nothing inside the older file is wrong, and the merge's prefixes are all in it, so the
    series check passes it. Only the branch says that slice 2 was written.
    """
    world.publish(SLICE_2)
    done = world.check(SLICE_1)
    assert done.returncode == 1
    assert f"{PREFIX} Drive 90, published 180" in done.stderr
    assert "lost episodes that were written and published" in done.stderr


def test_drive_ahead_passes_and_says_a_session_did_not_publish(world):
    world.publish(SLICE_1)
    done = world.check({PREFIX: 99, CONTROL: 2})
    assert done.returncode == 0, done.stderr
    assert f"{PREFIX} Drive 99, published 90" in done.stdout
    assert "a session ended without publishing" in done.stdout


def test_the_comparison_is_per_prefix_not_on_the_total(world):
    """91 against 91 in total, and Drive has lost an experiment episode."""
    world.publish({PREFIX: 90, CONTROL: 1})
    done = world.check({PREFIX: 89, CONTROL: 2})
    assert done.returncode == 1
    assert f"behind the published branch on {PREFIX}" in done.stderr


def test_a_remote_that_cannot_be_asked_stops(world):
    world.publish(SLICE_1)
    _git(world.checkout, "remote", "set-url", "origin", str(world.root / "nowhere.git"))
    done = world.check(SLICE_1)
    assert done.returncode == 1
    assert "the remote could not be asked" in done.stderr


def test_an_absent_branch_stops_and_names_the_override(world):
    done = world.check(SLICE_1)
    assert done.returncode == 1
    assert f"the remote holds no branch {BRANCH}" in done.stderr
    assert "deliberate override, which does not exist" in done.stderr


def test_a_blob_that_is_not_a_record_stops(world):
    world.publish(raw=b"not a record, but bytes at the record's path\n")
    done = world.check(SLICE_1)
    assert done.returncode == 1
    assert "could not be opened as a record" in done.stderr


def test_a_tip_without_the_record_stops(world):
    world.publish()
    done = world.check(SLICE_1)
    assert done.returncode == 1
    assert f"{ACTIVE_SERIES} could not be fetched from {BRANCH}" in done.stderr


def test_only_the_run_id_is_read(tmp_path, monkeypatch):
    """Both records are opened with one column allowed, and nothing else is asked for."""
    module = _load("check_drive_against_branch", "scripts/check_drive_against_branch.py")
    summary = sys.modules["publish_summary"]
    path = tmp_path / "record.sqlite"
    _record(path, SLICE_1)
    asked, seen = [], set()

    def spy(target, readable):
        asked.append(readable)
        guard = summary.guard_for(readable)

        def recording(action, table, column, database, source):
            if action == sqlite3.SQLITE_READ and column:
                seen.add((table, column))
            return guard(action, table, column, database, source)

        connection = sqlite3.connect(f"file:{target}?mode=ro", uri=True)
        connection.set_authorizer(recording)
        return connection

    monkeypatch.setattr(module, "open_guarded", spy)
    assert module.count(path) == SLICE_1
    assert asked == [frozenset({("episodes", "run_id")})]
    assert seen == {("episodes", "run_id")}

    connection = summary.open_guarded(path, module.RUN_ID_ONLY)
    with pytest.raises(sqlite3.DatabaseError, match="prohibited"):
        connection.execute("SELECT termination_reason FROM episodes").fetchall()
    connection.close()


def test_step_e_takes_the_record_from_the_branch_and_fails_closed() -> None:
    """K-216's count of a Drive copy is replaced by identity with the tip's blob (K-224).

    The record the session starts from is the tip's record, verified by blob id, which holds
    everything the branch was published with by construction. The step still stops on any
    failure of the branch and of the series check.
    """
    text = COLAB.read_text(encoding="utf-8")
    block = text[
        text.index("# >>> record from the branch") : text.index("# <<< record from the branch")
    ]
    assert block.index("scripts/record_from_branch.py") < block.index(
        "verify_series_merge.py --check"
    )
    commands = [line for line in block.splitlines() if not line.lstrip().startswith("#")]
    assert len([line for line in commands if line.lstrip().startswith("|| fail ")]) == 2
    assert not any("|| echo" in line or "|| true" in line for line in commands)
    assert "check_drive_against_branch.py" not in text


def _code_files() -> list[tuple[str, str]]:
    """Every Python and shell file under src, scripts and tests, and the notebook's code."""
    found = []
    for tree in ("src", "scripts", "tests"):
        for path in sorted((REPOSITORY / tree).rglob("*")):
            if path.suffix in (".py", ".sh") and "__pycache__" not in path.parts:
                found.append((path.relative_to(REPOSITORY).as_posix(), path.read_text("utf-8")))
    notebook = json.loads((REPOSITORY / "experiments/colab/zihin-colab.ipynb").read_text("utf-8"))
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] == "code":
            found.append((f"zihin-colab.ipynb cell {index}", "".join(cell["source"])))
    return found


def test_the_branch_name_is_written_once_in_code() -> None:
    """The publish script and the Drive check read the name from `zihin.declared` (K-221).

    A second spelling is how a value goes stale: renamed in one place and published to
    the old branch from the other.
    """
    holders = [where for where, text in _code_files() if RESULT_BRANCH in text]
    assert len(_code_files()) > 100
    assert holders == ["src/zihin/declared.py"]


def test_the_publish_script_and_the_drive_check_read_the_declared_name() -> None:
    publish = (REPOSITORY / "scripts/colab_publish_results.sh").read_text(encoding="utf-8")
    assert "from zihin.declared import RESULT_BRANCH" in publish
    check = _load("check_drive_against_branch", "scripts/check_drive_against_branch.py")
    assert check.RESULT_BRANCH is RESULT_BRANCH
