"""The path gate: a changed measurement-defining path passes only as a declared pair (K-222).

The driver compares every measurement-defining path between the experiment's first episode
and the running commit by git blob id. A path whose pair of blob ids is declared in
`zihin.declared.ACCEPTED_PATH_CHANGES` passes; any other difference stops the run with the
path and both blob ids. No flag accepts a change. These tests run the real gate on a real,
throwaway repository, and prove the declared entries against this repository's history.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

from zihin.declared import (
    ACCEPTED_PATH_CHANGES,
    CHANGED_AFTER_PHASE_ONE,
    EXPERIMENT_PREFIX,
    AcceptedChange,
    experiment_command_problems,
    run_command,
)
from zihin.records import changed_files, defines_measurement, path_verdicts

REPOSITORY = Path(__file__).resolve().parents[1]
# The commit of the experiment's first episode: every slice-1 manifest carries it (K-210).
FIRST_EPISODE_COMMIT = "5335818957a882d11cdfd3aaa5295c683556fad9"
AGENT = "src/zihin/recording_agent.py"
TEXT = "src/zihin/parameter_text.py"


def _driver():
    spec = importlib.util.spec_from_file_location(
        "run_experiment_for_the_gate", REPOSITORY / "scripts/run_experiment.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _git(root: Path, *args: str) -> str:
    identity = {
        "GIT_AUTHOR_NAME": "test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }
    done = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, **identity},
    )
    return done.stdout.strip()


def _commit(root: Path, files: dict[str, str | None]) -> str:
    for name, text in files.items():
        path = root / name
        if text is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "--allow-empty", "-m", "x")
    return _git(root, "rev-parse", "HEAD")


@pytest.fixture
def history(tmp_path, monkeypatch):
    """A first-episode commit, and a commit carrying the two changes phase 1 accepted."""
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    first = _commit(
        root, {AGENT: "agent v1\n", "src/zihin/slots.py": "slots v1\n", "README.md": "a\n"}
    )
    accepted = _commit(root, {AGENT: "agent v2\n", TEXT: "text v1\n"})
    monkeypatch.chdir(root)
    driver = _driver()
    driver.ACCEPTED_PATH_CHANGES = (
        AcceptedChange(
            AGENT,
            _git(root, "rev-parse", f"{first}:{AGENT}"),
            _git(root, "rev-parse", f"{accepted}:{AGENT}"),
            "K-219",
        ),
        AcceptedChange(TEXT, None, _git(root, "rev-parse", f"{accepted}:{TEXT}"), "K-223"),
    )
    monkeypatch.setattr(driver, "first_experiment_commit", lambda connection, prefix: first)
    return root, driver, first, accepted


def test_the_declared_pairs_pass_and_say_so(history, capsys):
    _, driver, _, accepted = history
    assert driver.path_change(None, EXPERIMENT_PREFIX, accepted) is True
    out = capsys.readouterr().out
    assert f"{AGENT}  " in out and "declared (K-219)" in out
    assert f"{TEXT}  absent -> " in out and "declared (K-223)" in out


def test_another_blob_on_a_declared_path_stops(history, capsys):
    root, driver, _, _ = history
    later = _commit(root, {AGENT: "agent v3\n"})
    with pytest.raises(SystemExit) as stopped:
        driver.path_change(None, EXPERIMENT_PREFIX, later)
    said = str(stopped.value.code)
    assert "STOPPED" in said and AGENT in said
    assert _git(root, "rev-parse", f"{later}:{AGENT}") in said
    assert "NOT DECLARED" in capsys.readouterr().out


def test_an_undeclared_path_stops(history):
    root, driver, _, _ = history
    later = _commit(root, {"src/zihin/slots.py": "slots v2\n"})
    with pytest.raises(SystemExit) as stopped:
        driver.path_change(None, EXPERIMENT_PREFIX, later)
    assert "src/zihin/slots.py" in str(stopped.value.code)


def test_an_undeclared_new_file_stops(history):
    root, driver, _, _ = history
    later = _commit(root, {"config/new.yaml": "new: 1\n"})
    with pytest.raises(SystemExit) as stopped:
        driver.path_change(None, EXPERIMENT_PREFIX, later)
    assert "config/new.yaml absent -> " in str(stopped.value.code)


def test_a_file_moved_off_the_list_stops(history):
    """A move shows under both names: the removal from the list is a change too."""
    root, driver, _, _ = history
    (root / "src/zihin/slots.py").rename(root / "docs-slots.txt")
    later = _commit(root, {})
    with pytest.raises(SystemExit) as stopped:
        driver.path_change(None, EXPERIMENT_PREFIX, later)
    assert "src/zihin/slots.py" in str(stopped.value.code) and "-> absent" in str(
        stopped.value.code
    )


def test_a_declared_path_put_back_to_its_first_content_passes_as_no_change(history):
    """Back to the first episode's bytes, the path no longer differs: nothing to accept."""
    root, driver, _, _ = history
    later = _commit(root, {AGENT: "agent v1\n", TEXT: None})
    assert driver.path_change(None, EXPERIMENT_PREFIX, later) is False


def test_the_driver_has_no_flag_that_accepts_a_change():
    driver = _driver()
    with pytest.raises(SystemExit):
        driver.parse(["dny", "--tasks", "10", "--accept-path-change"])
    assert experiment_command_problems(
        EXPERIMENT_PREFIX,
        ["uv", "run", "python", "scripts/run_experiment.py", "dny", "--tasks", "1", "--accept"],
    )


def test_the_notebook_runs_the_driver_without_a_flag():
    command = run_command()
    assert command[command.index("scripts/run_experiment.py") + 1 :] == ["dny", "--tasks", "10"]
    assert experiment_command_problems(EXPERIMENT_PREFIX, command) == []


def test_a_session_on_a_declared_change_hands_every_episode_the_flag(monkeypatch):
    """path_change_accepted is written per episode: 1 while a declared change is in effect."""
    driver = _driver()
    seen = []

    class Done:
        returncode = 0
        stdout = ""
        stderr = ""

    monkeypatch.setattr(driver.subprocess, "run", lambda command, **_: seen.append(command) or Done)
    driver.run_episode(
        "m", "t_1", "baseline", 0, 20, slice_number=3, session="s", accepted=True, name="n"
    )
    driver.run_episode(
        "m",
        "t_1",
        "baseline",
        0,
        3,
        slice_number=None,
        session=None,
        accepted=False,
        name="preflight",
        health_check=True,
    )
    assert "--path-change-accepted" in seen[0]
    assert "--path-change-accepted" not in seen[1]


# --- the declared entries, proven against this repository --------------------------------


def _history_here() -> bool:
    done = subprocess.run(
        ["git", "-C", str(REPOSITORY), "cat-file", "-e", f"{FIRST_EPISODE_COMMIT}^{{commit}}"],
        capture_output=True,
    )
    return done.returncode == 0


def _skip_without_history() -> None:
    if not _history_here():
        pytest.skip(
            "no git history here: the commit of the experiment's first episode is not in this "
            "checkout"
        )


def _working_blob(path: str) -> str:
    return subprocess.run(
        ["git", "-C", str(REPOSITORY), "hash-object", "--no-filters", path],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def test_every_declared_entry_names_a_measurement_defining_path():
    assert ACCEPTED_PATH_CHANGES
    for entry in ACCEPTED_PATH_CHANGES:
        assert defines_measurement(entry.path), entry.path
        assert entry.decision.startswith("K-"), entry


def test_every_declared_entry_is_the_content_at_the_first_episode_and_now():
    _skip_without_history()
    for entry in ACCEPTED_PATH_CHANGES:
        done = subprocess.run(
            [
                "git",
                "-C",
                str(REPOSITORY),
                "rev-parse",
                "--verify",
                "--quiet",
                f"{FIRST_EPISODE_COMMIT}:{entry.path}",
            ],
            capture_output=True,
            text=True,
        )
        first = done.stdout.strip() if done.returncode == 0 else None
        assert entry.first == first, entry.path
        assert entry.accepted == _working_blob(entry.path), entry.path


def test_every_changed_measurement_defining_path_is_declared():
    """As accepted during phase 1, or as changed after it."""
    _skip_without_history()
    tracked = subprocess.run(
        ["git", "-C", str(REPOSITORY), "diff", "--name-only", "--no-renames", FIRST_EPISODE_COMMIT],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    untracked = subprocess.run(
        ["git", "-C", str(REPOSITORY), "ls-files", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    changed = sorted(path for path in {*tracked, *untracked} if defines_measurement(path))
    accepted = [entry.path for entry in ACCEPTED_PATH_CHANGES]
    assert changed == sorted([*accepted, *CHANGED_AFTER_PHASE_ONE])


def test_a_change_after_phase_one_stops_the_driver():
    """A declared later change is not an accepted one: no episode runs on this tree."""
    _skip_without_history()
    assert all(defines_measurement(path) for path in CHANGED_AFTER_PHASE_ONE)
    changed = changed_files(FIRST_EPISODE_COMMIT, "HEAD")[1]
    verdicts = path_verdicts(FIRST_EPISODE_COMMIT, "HEAD", changed, ACCEPTED_PATH_CHANGES)
    refused = {path for path, *_, decision in verdicts if decision is None}
    assert refused == set(CHANGED_AFTER_PHASE_ONE)
