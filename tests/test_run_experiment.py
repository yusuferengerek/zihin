"""The experiment's driver: the stop rule, the slices, the plan and the summary (K-185).

**A measurement-defining change stops it.** Compared with the experiment's first
episode, not warned about: the slices on either side cannot be pooled. Only an
explicit flag goes on, and the runner writes the flag into every episode.

**A slice left open is finished first**, and a new slice takes the next tasks of
the declared order and nothing else.

**The summary is descriptive and pooled over conditions.**
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
from pathlib import Path

import pytest

from zihin.experiment import descriptive, episodes_of, run_identity
from zihin.records import (
    insert_episode,
    insert_run_manifest,
    insert_verifier_result,
    open_database,
)

REPOSITORY = Path(__file__).resolve().parents[1]
MODEL = "qwen2.5-coder:32b-instruct-q4_K_M"


def _driver():
    path = REPOSITORY / "scripts/run_experiment.py"
    spec = importlib.util.spec_from_file_location("run_experiment", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _manifest(run_id: str, commit: str) -> dict:
    return {
        "run_id": run_id,
        "created_at": "uptime:1.0",
        "model_tag": MODEL,
        "num_ctx_requested": 32768,
        "num_ctx_effective": 32768,
        "context_verified": 1,
        "kv_cache_type": "q8_0",
        "flash_attention": 1,
        "temperature": 0.2,
        "base_seed": 123,
        "keep_alive": "30m0s",
        "no_progress_limit": 40,
        "max_output_tokens": 4000,
        "max_prompt_characters": 50000,
        "model_server_env": {"OLLAMA_CONTEXT_LENGTH": "32768"},
        "appworld_version": "0.2.0.dev0",
        "appworld_commit": "a072b7a",
        "code_commit": commit,
        "instruction_file_digest": "0" * 64,
        "os_environment": "Linux / 3.11",
        "shield_mode": "shadow",
        "shield_config_digest": "a" * 64,
    }


def _episode(db, run_id: str, task: str, commit: str = "first", seconds: float = 60.0) -> None:
    insert_run_manifest(db, **_manifest(run_id, commit))
    episode_id = insert_episode(
        db,
        run_id=run_id,
        task_id=task,
        split="test_normal",
        condition="baseline",
        model_ref=MODEL,
        seed=1,
        sequence_in_run=1,
        model_load_state="cold",
        step_ceiling=20,
        started_at="uptime:1.0",
        duration_seconds=seconds,
    )
    insert_verifier_result(
        db, episode_id=episode_id, passed=0, num_passed_tests=0, num_failed_tests=1
    )


@pytest.fixture
def db(tmp_path):
    with open_database(tmp_path / "record.sqlite") as connection:
        _episode(connection, "bir1-a_1-a_1-32b", "a_1", commit="older")
        _episode(connection, "dny-baseline-s0-a_1-a_1-32b", "a_1", commit="first")
        _episode(connection, "dny-baseline-s1-a_1-a_1-32b", "a_1", commit="second")
        yield connection


# --- the stop rule ------------------------------------------------------------


def test_the_first_experiment_commit_is_the_first_dny_episodes(db) -> None:
    assert _driver().first_experiment_commit(db, "dny") == "first"


def test_no_experiment_episode_means_nothing_to_compare(tmp_path) -> None:
    with open_database(tmp_path / "empty.sqlite") as connection:
        assert _driver().path_change(connection, "dny", "anything") is False


def _changed(defining):
    return lambda a, b: (["README.md", *defining], list(defining))


def test_a_measurement_defining_change_stops_the_driver(db, monkeypatch, capsys) -> None:
    driver = _driver()
    monkeypatch.setattr(driver, "changed_files", _changed(["src/zihin/slots.py"]))
    with pytest.raises(SystemExit) as stopped:
        driver.path_change(db, "dny", "later")
    assert "STOPPED" in str(stopped.value)
    assert "src/zihin/slots.py" in capsys.readouterr().out


def test_no_flag_can_pass_a_change(db, monkeypatch) -> None:
    """The flag that once passed any change is gone (K-222); argparse refuses it."""
    driver = _driver()
    with pytest.raises(SystemExit):
        driver.parse(["dny", "--tasks", "1", "--accept-path-change"])
    assert "accept_path_change" not in driver.path_change.__code__.co_varnames


def test_a_change_outside_the_list_is_not_a_stop(db, monkeypatch) -> None:
    driver = _driver()
    monkeypatch.setattr(driver, "changed_files", _changed([]))
    assert driver.path_change(db, "dny", "later") is False


def test_the_first_commit_itself_is_not_a_change(db) -> None:
    assert _driver().path_change(db, "dny", "first") is False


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


def _commit(root: Path, files: dict[str, str]) -> str:
    for name, text in files.items():
        (root / name).write_text(text, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "x")
    return _git(root, "rev-parse", "HEAD")


@pytest.fixture
def lock_history(tmp_path):
    """A real repository: a first commit, one that changes only the lock, one only a document."""
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    first = _commit(root, {"uv.lock": "aiohttp 3.14.3\n", "README.md": "a\n"})
    lock = _commit(root, {"uv.lock": "aiohttp 3.14.4\n"})
    document = _commit(root, {"README.md": "b\n"})
    return root, first, lock, document


def test_a_lock_change_after_the_first_episode_stops_the_driver(
    lock_history, tmp_path, monkeypatch, capsys
) -> None:
    """K-208: the lock joined the measurement-defining paths before the first episode.

    The real `changed_files` runs on a real repository here, so the list itself is
    under test, not a stand-in for it. Mutation: removing `uv.lock` from
    `MEASUREMENT_DEFINING_PATHS`. The driver then runs past a dependency change and
    this test fails.
    """
    root, first, lock, _ = lock_history
    driver = _driver()
    monkeypatch.chdir(root)
    with open_database(tmp_path / "record.sqlite") as connection:
        _episode(connection, "dny-baseline-s0-a_1-a_1-32b", "a_1", commit=first)
        with pytest.raises(SystemExit) as stopped:
            driver.path_change(connection, "dny", lock)
    assert "STOPPED" in str(stopped.value)
    assert "  uv.lock" in capsys.readouterr().out


def test_a_document_change_after_the_first_episode_does_not_stop_the_driver(
    lock_history, tmp_path, monkeypatch
) -> None:
    """The negative side, on the same real repository: a path outside the list."""
    root, _, lock, document = lock_history
    driver = _driver()
    monkeypatch.chdir(root)
    with open_database(tmp_path / "record.sqlite") as connection:
        _episode(connection, "dny-baseline-s0-a_1-a_1-32b", "a_1", commit=lock)
        assert driver.path_change(connection, "dny", document) is False


def test_the_driver_passes_the_flag_to_the_runner_only_as_the_runner_names_it() -> None:
    source = (REPOSITORY / "scripts/run_experiment.py").read_text(encoding="utf-8")
    assert 'command.append("--path-change-accepted")' in source
    assert "allow-dirty" not in source.replace("It carries no `--allow-dirty-tree`", "")


def test_the_driver_has_no_dirty_tree_option() -> None:
    with pytest.raises(SystemExit):
        _driver().parse(["dny", "--tasks", "1", "--allow-dirty-tree"])


@pytest.mark.parametrize("argv", [["bir1", "--tasks", "1"], ["dny", "--tasks", "0"], ["dny"]])
def test_the_driver_runs_the_experiment_and_takes_a_positive_slice(argv) -> None:
    with pytest.raises(SystemExit):
        _driver().parse(argv)


# --- slices -------------------------------------------------------------------

ORDER = ["t1", "t2", "t3", "t4", "t5"]
COVERED = {"t1": True, "t2": False, "t3": True, "t4": True, "t5": True}


def _written(*tasks: str) -> set[str]:
    return {
        run_identity("dny", c, s, t, "32b") for t in tasks for c, s in episodes_of(t, COVERED[t], 3)
    }


def test_the_first_slice_takes_the_front_of_the_order() -> None:
    assert _driver().plan_slice({}, ORDER, 2, set(), COVERED, 3, "32b") == (1, ["t1", "t2"], True)


def test_an_open_slice_is_finished_before_a_new_one(monkeypatch) -> None:
    written = _written("t1")
    plan = _driver().plan_slice({1: ["t1", "t2"]}, ORDER, 3, written, COVERED, 3, "32b")
    assert plan == (1, ["t1", "t2"], False)


def test_a_finished_slice_is_followed_by_the_next_tasks() -> None:
    written = _written("t1", "t2")
    plan = _driver().plan_slice({1: ["t1", "t2"]}, ORDER, 3, written, COVERED, 3, "32b")
    assert plan == (2, ["t3", "t4", "t5"], True)


def test_an_uncovered_task_runs_the_baseline_only() -> None:
    assert episodes_of("t2", False, 3) == [("baseline", 0), ("baseline", 1), ("baseline", 2)]
    assert len(episodes_of("t1", True, 3)) == 9
    assert episodes_of("t1", True, 3)[:3] == [
        ("baseline", 0),
        ("skills_failures", 0),
        ("irrelevant_retrieval", 0),
    ]


# --- the summary --------------------------------------------------------------


def test_the_summary_is_pooled_and_counts_finished_tasks(db) -> None:
    sets = {
        "phase_one": {"seeds": 2, "episodes": 2},
        "per_task": {"a_1": {"skills_failures": {"covered": False}}},
    }
    summary = descriptive(db, sets, "dny", "32b")
    assert summary == {
        "tasks_finished": 1,
        "tasks": 1,
        "episodes": 2,
        "episodes_planned": 2,
        "mean_duration_seconds": 60.0,
    }
