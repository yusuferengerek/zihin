"""Each Colab environment measurement is identifiable, kept, published and joinable.

The measurement used to be one file that every session overwrote, naming no session,
boot, commit or time, so no slice could be tied to the runtime it ran on. These tests pin
the four identity fields in the record's own forms, one file per measurement session, the
join from a slice's session to its measurement, the guard reading the producer's own output
(K-132), and the publish step carrying every measurement.
"""

from __future__ import annotations

import datetime
import importlib.util
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from zihin import colab_environment as env

REPOSITORY = Path(__file__).resolve().parents[1]
BOOT_A = "0123abcd-1111-2222-3333-444455556666"
BOOT_B = "89efcdab-7777-8888-9999-000011112222"
COMMIT = "a" * 40


def _at(hour: int, minute: int = 0) -> datetime.datetime:
    return datetime.datetime(2026, 11, 23, hour, minute, 5, tzinfo=datetime.UTC)


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, REPOSITORY / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _measurement(boot: str, when: datetime.datetime) -> dict:
    return {**env.identity(boot=boot, commit=COMMIT, now=when), "model": "m", "residency": {}}


def test_the_identity_takes_the_records_forms():
    """Session id as the driver writes it, boot and commit in full, time as SQLite writes it."""
    fields = env.identity(boot=BOOT_A, commit=COMMIT, now=_at(14, 3))
    assert fields == {
        "session_id": "20261123T140305Z-0123abcd",
        "boot_id": BOOT_A,
        "commit": COMMIT,
        "measured_at_utc": "2026-11-23 14:03:05",
    }


def test_the_session_id_is_the_drivers_own_form(monkeypatch):
    driver = _load("run_experiment_for_env", "scripts/run_experiment.py")
    monkeypatch.setattr(driver, "boot_id", lambda: BOOT_A)
    produced = driver.session_id()
    started, prefix = env.session_start(produced)
    assert prefix == BOOT_A[:8]
    assert env.session_id(started, BOOT_A) == produced


def test_a_measurement_without_its_identity_is_not_written(tmp_path):
    report = _measurement(BOOT_A, _at(9))
    del report["boot_id"]
    with pytest.raises(env.EnvironmentRecordError, match="boot_id"):
        env.write(report, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_two_sessions_leave_two_measurements(tmp_path):
    first = env.write(_measurement(BOOT_A, _at(9)), tmp_path)
    second = env.write(_measurement(BOOT_B, _at(10)), tmp_path)
    assert first != second
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "20261123T090005Z-0123abcd.json",
        "20261123T100005Z-89efcdab.json",
    ]
    assert [r["boot_id"] for r in env.read_all(tmp_path)] == [BOOT_A, BOOT_B]


def test_a_measurement_is_never_overwritten(tmp_path):
    env.write(_measurement(BOOT_A, _at(9)), tmp_path)
    before = (tmp_path / "20261123T090005Z-0123abcd.json").read_bytes()
    changed = {**_measurement(BOOT_A, _at(9)), "model": "another"}
    with pytest.raises(env.EnvironmentRecordError, match="never overwritten"):
        env.write(changed, tmp_path)
    assert (tmp_path / "20261123T090005Z-0123abcd.json").read_bytes() == before


def test_a_slice_joins_to_the_latest_measurement_of_its_boot_before_it(tmp_path):
    env.write(_measurement(BOOT_A, _at(10)), tmp_path)
    env.write(_measurement(BOOT_B, _at(11)), tmp_path)
    env.write(_measurement(BOOT_A, _at(12)), tmp_path)
    slice_at = lambda hour, boot: env.session_id(_at(hour, 30), boot)  # noqa: E731
    assert env.for_session(slice_at(11, BOOT_A), tmp_path)["session_id"].startswith("20261123T1000")
    assert env.for_session(slice_at(13, BOOT_A), tmp_path)["session_id"].startswith("20261123T1200")
    assert env.for_session(slice_at(11, BOOT_B), tmp_path)["boot_id"] == BOOT_B


def test_a_slice_of_another_boot_or_before_any_measurement_joins_to_nothing(tmp_path):
    env.write(_measurement(BOOT_A, _at(10)), tmp_path)
    assert env.for_session(env.session_id(_at(11), BOOT_B), tmp_path) is None
    assert env.for_session(env.session_id(_at(9), BOOT_A), tmp_path) is None


def test_the_guard_reads_what_the_measurement_writes(tmp_path):
    """K-132: the guard is fed the producer's own output, not a hand-made file."""
    producer = _load(
        "measure_colab_environment_for_test", "scripts/setup/measure_colab_environment.py"
    )
    guard = _load(
        "require_colab_environment_for_test", "scripts/setup/require_colab_environment.py"
    )
    fields = {"model": producer.MODEL, "residency": {"state": "resident"}}
    producer.record(fields, tmp_path, env.identity(boot=BOOT_A, commit=COMMIT, now=_at(9)))
    producer.record(fields, tmp_path, env.identity(boot=BOOT_A, commit=COMMIT, now=_at(10)))
    producer.record(fields, tmp_path, env.identity(boot=BOOT_B, commit=COMMIT, now=_at(11)))
    chosen = guard.this_boots_measurement(tmp_path, BOOT_A)
    assert chosen["session_id"] == "20261123T100005Z-0123abcd"
    assert chosen["model"] == producer.MODEL
    with pytest.raises(SystemExit, match="no environment measurement of this boot"):
        guard.this_boots_measurement(tmp_path, "ffffffff-0000-0000-0000-000000000000")


def _publish_block() -> str:
    text = (REPOSITORY / "scripts/colab_publish_results.sh").read_text(encoding="utf-8")
    match = re.search(
        r"# >>> environment measurements\n(.*?)# <<< environment measurements\n", text, re.S
    )
    assert match, "the publish script has no environment-measurement block"
    return match.group(1)


def _repository_with(tmp_path: Path, names: list[str]) -> Path:
    root = tmp_path / "checkout"
    (root / "results/colab-ortam").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    for name in names:
        (root / "results/colab-ortam" / name).write_text("{}", encoding="utf-8")
    return root


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash is not available")
def test_the_publish_step_stages_every_measurement(tmp_path):
    root = _repository_with(
        tmp_path, ["20261123T090005Z-0123abcd.json", "20261123T100005Z-89efcdab.json"]
    )
    done = subprocess.run(
        ["bash", "-c", "set -euo pipefail\n" + _publish_block()],
        cwd=root,
        capture_output=True,
        text=True,
        env={**os.environ, "GIT_CONFIG_NOSYSTEM": "1"},
    )
    assert done.returncode == 0, done.stderr
    staged = subprocess.run(
        ["git", "ls-files", "results/colab-ortam"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert staged == [
        "results/colab-ortam/20261123T090005Z-0123abcd.json",
        "results/colab-ortam/20261123T100005Z-89efcdab.json",
    ]


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash is not available")
def test_the_publish_step_goes_on_when_no_measurement_was_taken(tmp_path):
    root = _repository_with(tmp_path, [])
    done = subprocess.run(
        ["bash", "-c", "set -euo pipefail\n" + _publish_block()],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr


def test_the_old_single_file_is_left_alone_and_read_by_nothing():
    """`results/colab-ortam.json` is the record of the last measurement under the old
    scheme; it stays tracked and no reader names it."""
    for relative in (
        "scripts/setup/measure_colab_environment.py",
        "scripts/setup/require_colab_environment.py",
    ):
        assert "colab-ortam.json" not in (REPOSITORY / relative).read_text(encoding="utf-8"), (
            relative
        )
    assert json.loads((REPOSITORY / "results/colab-ortam.json").read_text(encoding="utf-8"))
