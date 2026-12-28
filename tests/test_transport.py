"""The record travels on the results branch: from its tip, and back after every task (K-224).

Design T1. A session takes the record at the tip of the results branch onto the runtime's disk,
verified by blob id; Drive is optional and a record on it is only compared. During a slice the
driver publishes the whole record after every finished task through the session-end publish
path: built on the tip, never forced, two permitted lines. A failed publish is loud and does
not stop the slice; three in a row stop it at a task boundary. A half-written task is
completed, not run twice. These tests use the real scripts against throwaway local remotes.
"""

from __future__ import annotations

import importlib.util
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from zihin.declared import RESULT_BRANCH
from zihin.experiment import episodes_of, run_identity
from zihin.records import (
    ACTIVE_SERIES,
    insert_episode,
    insert_run_manifest,
    insert_verifier_result,
    open_database,
)

REPOSITORY = Path(__file__).resolve().parents[1]
PUBLISH = REPOSITORY / "scripts/colab_publish_results.sh"
RESTORE = REPOSITORY / "scripts/record_from_branch.py"
BRANCH = RESULT_BRANCH
SLUG = "owner/results"
URL = f"https://github.com/{SLUG}.git"
SHORT = "32b"


def _git(cwd: Path, *args: str, check: bool = True) -> str:
    identity = {
        "GIT_AUTHOR_NAME": "test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }
    done = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        check=check,
        timeout=120,
        env={**os.environ, **identity},
    )
    return done.stdout.strip()


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, REPOSITORY / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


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


def _task(path: Path, task: str, cells: int = 3) -> None:
    """Scored experiment episodes of one task, as the runner leaves them."""
    db = open_database(path)
    with db:
        for seed in range(cells):
            run_id = run_identity("dny", "baseline", seed, task, SHORT)
            insert_run_manifest(db, **_manifest(run_id))
            episode = insert_episode(
                db,
                run_id=run_id,
                task_id=task,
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
                duration_seconds=60.0,
            )
            insert_verifier_result(db, episode_id=episode, passed=1, num_passed_tests=3)
    db.close()


def _run_ids(path: Path) -> set[str]:
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return {row[0] for row in connection.execute("SELECT run_id FROM episodes")}
    finally:
        connection.close()


# --- the publish after every task, through the real script ----------------------------


@pytest.fixture
def session(tmp_path) -> dict:
    """A session's checkout, a bare remote answering for GitHub, and shims for uv and git."""
    remote = tmp_path / "remote.git"
    _git(tmp_path, "init", "-q", "--bare", str(remote))
    work = tmp_path / "work"
    _git(tmp_path, "init", "-q", "-b", "main", str(work))
    _git(work, "config", "user.email", "test@example.invalid")
    _git(work, "config", "user.name", "test")
    _git(work, "config", f"url.{remote}.insteadOf", URL)
    (work / ".gitignore").write_text("*.sqlite\n*.log\n", encoding="utf-8")
    (work / "code.txt").write_text("code 1\n", encoding="utf-8")
    (work / "results").mkdir()
    (work / "results/kept.json").write_text("{}\n", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "code 1")
    shims = tmp_path / "bin"
    shims.mkdir()
    (shims / "uv").write_text(
        "#!/bin/sh\n"
        f'[ "$1" = run ] && [ "$2" = --project ] && [ "$3" = "{REPOSITORY}" ] '
        '&& [ "$4" = python ] || { echo "unexpected uv call: $*" >&2; exit 97; }\n'
        "shift 4\n"
        f'exec "{sys.executable}" "$@"\n',
        encoding="utf-8",
    )
    (shims / "uv").chmod(0o755)
    real_git = shutil.which("git")
    race = tmp_path / "race.flag"
    racer = tmp_path / "racer"
    # A push that another publisher wins: once armed, the competing commit lands first.
    (shims / "git").write_text(
        "#!/bin/sh\n"
        f'if [ "$1" = push ] && [ -f "{race}" ]; then\n'
        f'  rm -f "{race}"\n'
        f'  "{real_git}" -C "{racer}" push -q origin HEAD:refs/heads/{BRANCH}\n'
        "fi\n"
        f'exec "{real_git}" "$@"\n',
        encoding="utf-8",
    )
    (shims / "git").chmod(0o755)
    env = {
        **os.environ,
        "PATH": f"{shims}{os.pathsep}{os.environ.get('PATH', '')}",
        "ZIHIN_WORKDIR": str(work),
        "ZIHIN_REPO_SLUG": SLUG,
        "GITHUB_TOKEN": "not-used-by-a-local-remote",
        "GIT_TERMINAL_PROMPT": "0",
    }
    return {
        "work": work,
        "remote": remote,
        "env": env,
        "race": race,
        "racer": racer,
        "record": work / ACTIVE_SERIES,
    }


def _publish(session: dict) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", str(PUBLISH), "dny"],
        env=session["env"],
        capture_output=True,
        text=True,
        timeout=600,
    )


def _tip(session: dict) -> str | None:
    return (
        _git(session["remote"], "for-each-ref", "--format=%(objectname)", f"refs/heads/{BRANCH}")
        or None
    )


def _published_ids(session: dict, tmp_path: Path) -> set[str]:
    target = tmp_path / "published.sqlite"
    with target.open("wb") as handle:
        subprocess.run(
            [
                "git",
                "-C",
                str(session["remote"]),
                "cat-file",
                "blob",
                f"{_tip(session)}:{ACTIVE_SERIES}",
            ],
            stdout=handle,
            check=True,
        )
    return _run_ids(target)


def test_every_task_publish_lands_on_the_last_and_carries_the_whole_record(session, tmp_path):
    _task(session["record"], "t1_1")
    assert _publish(session).returncode == 0
    first = _tip(session)
    _task(session["record"], "t2_1")
    done = _publish(session)
    assert done.returncode == 0, done.stdout + done.stderr
    second = _tip(session)
    assert _git(session["work"], "rev-list", "--parents", "-n", "1", second).split()[1:] == [first]
    assert _published_ids(session, tmp_path) == _run_ids(session["record"])
    assert len(_run_ids(session["record"])) == 6


def test_a_push_rejected_in_the_middle_loses_nothing_that_follows(session, tmp_path):
    _task(session["record"], "t1_1")
    assert _publish(session).returncode == 0
    first = _tip(session)
    hook = session["remote"] / "hooks/pre-receive"
    hook.write_text("#!/bin/sh\necho refused by the test >&2\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    _task(session["record"], "t2_1")
    refused = _publish(session)
    assert refused.returncode == 1
    assert "PUSH DID NOT LAND" in refused.stderr
    assert _tip(session) == first
    hook.unlink()
    _task(session["record"], "t3_1")
    done = _publish(session)
    assert done.returncode == 0, done.stdout + done.stderr
    assert _published_ids(session, tmp_path) == _run_ids(session["record"])
    assert len(_run_ids(session["record"])) == 9


def test_a_tip_that_moved_underneath_is_built_on_not_replaced(session):
    _task(session["record"], "t1_1")
    assert _publish(session).returncode == 0
    other = session["racer"]
    _git(other.parent, "clone", "-q", "--branch", BRANCH, str(session["remote"]), str(other))
    (other / "results/other.json").write_text('{"another": 1}\n', encoding="utf-8")
    _git(other, "add", "-f", "results/other.json")
    _git(other, "commit", "-q", "-m", "another publisher")
    _git(other, "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}")
    moved = _tip(session)
    _task(session["record"], "t2_1")
    done = _publish(session)
    assert done.returncode == 0, done.stdout + done.stderr
    assert (
        _git(session["work"], "rev-list", "--parents", "-n", "1", _tip(session)).split()[1] == moved
    )


def test_a_push_that_loses_a_race_is_refused_not_forced(session):
    """Another commit lands between the fetch and the push: the push fails, nothing is lost."""
    _task(session["record"], "t1_1")
    assert _publish(session).returncode == 0
    other = session["racer"]
    _git(other.parent, "clone", "-q", "--branch", BRANCH, str(session["remote"]), str(other))
    (other / "results/race.json").write_text('{"race": 1}\n', encoding="utf-8")
    _git(other, "add", "-f", "results/race.json")
    _git(other, "commit", "-q", "-m", "the winner of the race")
    winner = _git(other, "rev-parse", "HEAD")
    session["race"].write_text("armed\n", encoding="utf-8")
    _task(session["record"], "t2_1")
    lost = _publish(session)
    assert lost.returncode == 1
    assert "PUSH DID NOT LAND" in lost.stderr
    assert _tip(session) == winner
    done = _publish(session)
    assert done.returncode == 0, done.stdout + done.stderr
    assert (
        _git(session["work"], "rev-list", "--parents", "-n", "1", _tip(session)).split()[1]
        == winner
    )


def test_the_session_end_publish_after_the_last_task_changes_nothing(session):
    _task(session["record"], "t1_1")
    assert _publish(session).returncode == 0
    tip = _tip(session)
    again = _publish(session)
    assert again.returncode == 0, again.stdout + again.stderr
    assert "nothing new to push" in again.stdout
    assert _tip(session) == tip


def test_a_log_is_never_published(session, tmp_path):
    (session["work"] / "results/failed-episode.log").write_text("stderr\n", encoding="utf-8")
    _task(session["record"], "t1_1")
    assert _publish(session).returncode == 0
    names = _git(session["remote"], "ls-tree", "-r", "--name-only", _tip(session)).splitlines()
    assert not [name for name in names if name.endswith(".log")]
    assert ACTIVE_SERIES in names


# --- the session's record is the tip's blob --------------------------------------------


def _counts_record(path: Path, dny: int, dnyk: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    with connection:
        connection.execute("CREATE TABLE episodes (episode_id INTEGER PRIMARY KEY, run_id TEXT)")
        rows = [(f"dny-r{i}-t_{i}-32b",) for i in range(dny)]
        rows += [(f"dnyk-onkontrol{i}-p_1-p_1-32b",) for i in range(dnyk)]
        connection.executemany("INSERT INTO episodes (run_id) VALUES (?)", rows)
    connection.close()


@pytest.fixture
def published(tmp_path) -> dict:
    """A remote whose results branch holds a record of 90 and 1, and a session's checkout."""
    remote = tmp_path / "remote.git"
    _git(tmp_path, "init", "-q", "--bare", str(remote))
    publisher = tmp_path / "publisher"
    checkout = tmp_path / "checkout"
    for repository in (publisher, checkout):
        repository.mkdir()
        _git(repository, "init", "-q")
        _git(repository, "remote", "add", "origin", str(remote))
    _counts_record(publisher / ACTIVE_SERIES, 90, 1)
    _git(publisher, "add", "-A")
    _git(publisher, "commit", "-q", "-m", "publish")
    _git(publisher, "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}")
    (checkout / "README.md").write_text("checkout\n", encoding="utf-8")
    _git(checkout, "add", "-A")
    _git(checkout, "commit", "-q", "-m", "main")
    tip = _git(publisher, "rev-parse", "HEAD")
    blob = _git(publisher, "rev-parse", f"HEAD:{ACTIVE_SERIES}")
    return {"checkout": checkout, "tip": tip, "blob": blob, "tmp": tmp_path}


def _restore(published: dict, drive: Path | None = None) -> subprocess.CompletedProcess:
    command = [
        sys.executable,
        str(RESTORE),
        "--output",
        str(published["checkout"] / ACTIVE_SERIES),
        "--checkout",
        str(published["checkout"]),
        "--branch",
        BRANCH,
    ]
    if drive is not None:
        command += ["--drive", str(drive)]
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    return subprocess.run(command, capture_output=True, text=True, timeout=120, env=environment)


def _blob_of(path: Path) -> str:
    return subprocess.run(
        ["git", "hash-object", "--no-filters", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def test_the_session_record_is_the_tip_blob(published):
    done = _restore(published)
    assert done.returncode == 0, done.stderr
    assert _blob_of(published["checkout"] / ACTIVE_SERIES) == published["blob"]
    line = done.stdout.strip().splitlines()[0]
    assert line.startswith(
        f"record: {BRANCH}@{published['tip'][:7]}, blob {published['blob'][:12]}"
    )
    assert "dny 90, dnyk 1" in line
    # No tracked file changed: the branch was not checked out.
    assert _git(published["checkout"], "status", "--porcelain", "--untracked-files=no") == ""
    assert _git(published["checkout"], "branch", "--show-current") != BRANCH


def test_a_drive_link_left_by_an_older_session_is_replaced(published):
    drive = published["tmp"] / "drive/zihin-3.sqlite"
    _counts_record(drive, 80, 1)
    target = published["checkout"] / ACTIVE_SERIES
    target.parent.mkdir(parents=True, exist_ok=True)
    target.symlink_to(drive)
    before = _blob_of(drive)
    assert _restore(published).returncode == 0
    assert not target.is_symlink()
    assert _blob_of(target) == published["blob"]
    assert _blob_of(drive) == before


def test_a_drive_copy_behind_the_branch_is_reported_and_not_used(published):
    drive = published["tmp"] / "drive/zihin-3.sqlite"
    _counts_record(drive, 80, 1)
    done = _restore(published, drive)
    assert done.returncode == 0, done.stderr
    assert "dny Drive 80, published 90" in done.stdout and "Not used" in done.stdout
    assert _blob_of(published["checkout"] / ACTIVE_SERIES) == published["blob"]


def test_a_drive_copy_ahead_of_the_branch_stops(published):
    drive = published["tmp"] / "drive/zihin-3.sqlite"
    _counts_record(drive, 99, 1)
    done = _restore(published, drive)
    assert done.returncode == 1
    assert "Drive is ahead on dny" in done.stderr


def test_a_missing_branch_stops(published):
    _git(published["checkout"], "remote", "set-url", "origin", str(published["tmp"] / "empty.git"))
    _git(published["tmp"], "init", "-q", "--bare", str(published["tmp"] / "empty.git"))
    done = _restore(published)
    assert done.returncode == 1
    assert f"the remote holds no branch {BRANCH}" in done.stderr


def test_the_bootstrap_takes_the_record_from_the_branch_and_links_nothing():
    text = (REPOSITORY / "scripts/colab_bootstrap.sh").read_text(encoding="utf-8")
    block = text[
        text.index("# >>> record from the branch") : text.index("# <<< record from the branch")
    ]
    commands = [line for line in block.splitlines() if not line.lstrip().startswith("#")]
    assert any("scripts/record_from_branch.py" in line for line in commands)
    assert block.index("record_from_branch.py") < block.index("verify_series_merge.py --check")
    assert not [
        line for line in text.splitlines() if line.lstrip().startswith("ln ") and "results" in line
    ]


# --- the driver: a publish after every task, loud failures, completed tasks -------------


@pytest.fixture
def driver(monkeypatch, tmp_path):
    module = _load("run_experiment_for_transport", "scripts/run_experiment.py")
    monkeypatch.setenv("ZIHIN_FAILED_EPISODE_LOGS", str(tmp_path / "failed"))
    events: list[tuple] = []

    def episode(model, task, condition, seed, ceiling, **_):
        events.append(("episode", task, condition, seed))
        return 0

    monkeypatch.setattr(module, "run_episode", episode)
    module.events = events
    return module


LOST = "git push reported a failure; the remote is asked below\nPUSH DID NOT LAND: local abc\n"


def _publishes(module, answers):
    answers = iter(answers)

    def publish(prefix):
        code = next(answers)
        module.events.append(("publish", code))
        return (0, f"published: {BRANCH} at abc\n", "") if code == 0 else (1, "", LOST)

    return publish


def _slice(module, tasks, written=frozenset()):
    module.run_slice(
        "dny",
        SHORT,
        tasks,
        dict.fromkeys(tasks, True),
        3,
        set(written),
        model="m",
        number=2,
        session="s",
        accepted=True,
        ceiling_of=lambda task: 20,
    )


def test_a_publish_follows_every_finished_task_and_never_an_episode(driver, monkeypatch):
    monkeypatch.setattr(driver, "publish_record", _publishes(driver, [0, 0]))
    _slice(driver, ["t1_1", "t2_1"])
    kinds = [event[0] for event in driver.events]
    assert kinds == ["episode"] * 9 + ["publish"] + ["episode"] * 9 + ["publish"]


def test_a_failed_publish_is_loud_and_the_slice_goes_on(driver, monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(driver, "publish_record", _publishes(driver, [1, 0]))
    _slice(driver, ["t1_1", "t2_1"])
    out = capsys.readouterr().out
    assert "PUBLISH FAILED after t1_1 (exit 1), 1 in a row" in out
    assert len([e for e in driver.events if e[0] == "episode"]) == 18
    assert "1 in a row: PUSH DID NOT LAND: local abc." in out
    logs = list((tmp_path / "failed").glob("*publish-after-t1_1.log"))
    assert logs and logs[0].read_text(encoding="utf-8").endswith(f"--- stderr\n{LOST}\n")


def test_the_remotes_warning_does_not_take_the_verdicts_place(session, driver, monkeypatch, capsys):
    """The real script against a remote that accepts the push and warns, as GitHub does.

    The second publish, because its verdict names the previous tip and is the longest.
    """
    _task(session["record"], "t1_1")
    assert _publish(session).returncode == 0
    previous = _tip(session)
    hook = session["remote"] / "hooks/post-receive"
    hook.write_text(
        "#!/bin/sh\n"
        "echo 'warning: File results/zihin-3.sqlite is 50.90 MB' >&2\n"
        "echo >&2\n"
        "echo 'warning: GH001: Large files detected.' >&2\n",
        encoding="utf-8",
    )
    hook.chmod(0o755)
    _task(session["record"], "t2_1")
    done = _publish(session)
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.stderr.rstrip().endswith("GH001: Large files detected.")
    monkeypatch.setattr(
        driver, "publish_record", lambda prefix: (done.returncode, done.stdout, done.stderr)
    )
    assert driver.after_task_publish("dny", "t2_1", "s", failed=2) == 0
    first, *rest = capsys.readouterr().out.splitlines()
    assert first.startswith(
        f"  published after t2_1: published: {BRANCH} at {_tip(session)} (code "
    )
    assert first.endswith(f", previous tip {previous})")
    assert rest == [
        "    warning during the publish: remote: warning: File results/zihin-3.sqlite is 50.90 MB",
        "    warning during the publish: remote: warning: GH001: Large files detected.",
    ]


def test_a_publish_without_a_warning_prints_one_line(driver, monkeypatch, capsys):
    monkeypatch.setattr(driver, "publish_record", _publishes(driver, [0]))
    assert driver.after_task_publish("dny", "t1_1", "s", failed=0) == 0
    assert capsys.readouterr().out == f"  published after t1_1: published: {BRANCH} at abc\n"


def test_the_publish_streams_reach_the_driver_apart(driver, monkeypatch, tmp_path):
    script = tmp_path / "publish.sh"
    script.write_text('echo "verdict for $1"\necho "from the remote" >&2\nexit 3\n')
    monkeypatch.setattr(driver, "PUBLISH", script)
    assert driver.publish_record("dny") == (3, "verdict for dny\n", "from the remote\n")


def test_three_failed_publishes_in_a_row_stop_at_a_task_boundary(driver, monkeypatch):
    monkeypatch.setattr(driver, "publish_record", _publishes(driver, [1, 1, 1, 1]))
    with pytest.raises(SystemExit) as stopped:
        _slice(driver, ["t1_1", "t2_1", "t3_1", "t4_1"])
    assert "3 per-task publishes failed in a row" in str(stopped.value.code)
    assert not [e for e in driver.events if e[0] == "episode" and e[1] == "t4_1"]
    assert driver.events[-1] == ("publish", 1)


def test_a_success_between_failures_starts_the_count_again(driver, monkeypatch):
    monkeypatch.setattr(driver, "publish_record", _publishes(driver, [1, 1, 0, 1, 1]))
    _slice(driver, ["t1_1", "t2_1", "t3_1", "t4_1", "t5_1"])
    assert len([e for e in driver.events if e[0] == "episode"]) == 45


def test_a_task_half_written_at_a_crash_is_completed_not_run_twice(driver, monkeypatch):
    monkeypatch.setattr(driver, "publish_record", _publishes(driver, [0]))
    cells = episodes_of("t1_1", True, 3)
    written = {run_identity("dny", c, s, "t1_1", SHORT) for c, s in cells[:4]}
    _slice(driver, ["t1_1"], written)
    ran = [(e[2], e[3]) for e in driver.events if e[0] == "episode"]
    assert ran == cells[4:]
    assert driver.events[-1] == ("publish", 0)


def test_a_failed_episode_leaves_its_whole_output_outside_the_checkout(
    monkeypatch, tmp_path, capsys
):
    module = _load("run_experiment_for_logs", "scripts/run_experiment.py")
    monkeypatch.setenv("ZIHIN_FAILED_EPISODE_LOGS", str(tmp_path / "failed"))
    stdout = "out line\n" * 2000
    stderr = "Traceback (most recent call last):\n" + "frame\n" * 3000 + "TypeError: bytes\n"

    class Done:
        returncode = 3

    Done.stdout, Done.stderr = stdout, stderr
    monkeypatch.setattr(module.subprocess, "run", lambda command, **_: Done)
    code = module.run_episode(
        "m",
        "t_1",
        "baseline",
        0,
        20,
        slice_number=2,
        session="s",
        accepted=True,
        name="dny-baseline-s0-t_1",
    )
    assert code == 3
    (log,) = (tmp_path / "failed").glob("*.log")
    text = log.read_text(encoding="utf-8")
    assert stdout in text and stderr in text and "exit: 3" in text
    assert str(log) in capsys.readouterr().out
    assert REPOSITORY not in log.resolve().parents


def test_a_log_directory_inside_the_checkout_is_refused(monkeypatch):
    module = _load("run_experiment_for_log_place", "scripts/run_experiment.py")
    monkeypatch.setenv("ZIHIN_FAILED_EPISODE_LOGS", str(REPOSITORY / "results/failed"))
    with pytest.raises(SystemExit) as refused:
        module.failure_log_directory()
    assert "inside the checkout" in str(refused.value.code)
