"""The lock comparison's verdicts and its normalization (S-85).

The episode half of `scripts/setup/measure_lock_effect.py` needs a model server and
AppWorld. The comparison half is pure, and it is the half that decides what is written
under S-85: a verdict that called two differing locks equal would close the record on
nothing, and one that ignored a difference within a lock would read noise as an effect.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parents[1]


def _tool():
    path = REPOSITORY / "scripts/setup/measure_lock_effect.py"
    spec = importlib.util.spec_from_file_location("measure_lock_effect", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _report(
    tmp_path: Path, label: str, lock: str, trajectory: str, keys: tuple[str, ...] = ()
) -> str:
    digests = {name: f"{name}-{trajectory}" for name in _tool().DIGESTS}
    report = {
        "label": label,
        "lock_sha256": lock,
        "normalized_keys": list(keys),
        "digests": digests,
        "model_exchanges": [trajectory],
        "appworld_calls": [trajectory],
    }
    path = tmp_path / f"{label}.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    return str(path)


def _verdict(capsys, paths: list[str]) -> str:
    _tool().main(["compare", *paths])
    return capsys.readouterr().out.strip().splitlines()[-1]


def test_equal_runs_under_both_locks_read_as_the_same_trajectory(tmp_path, capsys):
    paths = [_report(tmp_path, f"{lock}-{i}", lock, "t") for lock in ("old", "new") for i in (1, 2)]
    assert _verdict(capsys, paths) == (
        "VERDICT: the two locks produce the same trajectory; within each lock the runs agree"
    )


def test_a_difference_between_the_locks_is_reported(tmp_path, capsys):
    paths = [_report(tmp_path, f"old-{i}", "old", "a") for i in (1, 2)]
    paths += [_report(tmp_path, f"new-{i}", "new", "b") for i in (1, 2)]
    assert _verdict(capsys, paths) == (
        "VERDICT: the two locks differ beyond what one lock differs from itself"
    )


def test_a_difference_within_one_lock_blocks_the_verdict(tmp_path, capsys):
    paths = [
        _report(tmp_path, "old-1", "old", "a"),
        _report(tmp_path, "old-2", "old", "b"),
        _report(tmp_path, "new-1", "new", "a"),
        _report(tmp_path, "new-2", "new", "a"),
    ]
    assert "cannot separate the locks" in _verdict(capsys, paths)


def test_reports_under_different_normalizations_are_refused(tmp_path):
    paths = [
        _report(tmp_path, "old-1", "old", "a"),
        _report(tmp_path, "new-1", "new", "a", keys=("access_token",)),
    ]
    with pytest.raises(SystemExit, match="different normalizations"):
        _tool().main(["compare", *paths])


def test_normalization_replaces_only_the_named_key():
    tool = _tool()
    value = {"access_token": "x", "nested": [{"access_token": "y", "kept": 1}], "kept": 2}
    assert tool.normalized(value, frozenset({"access_token"})) == {
        "access_token": tool.MARKER,
        "nested": [{"access_token": tool.MARKER, "kept": 1}],
        "kept": 2,
    }
    assert tool.normalized(value, frozenset()) is value


def _replay_report(tmp_path: Path, label: str, lock: str, responses: str) -> str:
    report = {
        "label": label,
        "lock_sha256": lock,
        "normalized_keys": [],
        "digests": {
            "appworld_requests": "q",
            "appworld_responses": responses,
            "trajectory": responses,
        },
        "appworld_calls": [responses],
    }
    path = tmp_path / f"{label}.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    return str(path)


def test_replay_reports_are_compared_on_the_digests_they_carry(tmp_path, capsys):
    """A replay carries no model digests; the comparison uses the ones it has."""
    paths = [
        _replay_report(tmp_path, f"{lock}-r{i}", lock, "s")
        for lock in ("old", "new")
        for i in (1, 2)
    ]
    assert _verdict(capsys, paths) == (
        "VERDICT: the two locks produce the same trajectory; within each lock the runs agree"
    )


def test_a_replay_that_answers_differently_under_the_other_lock_is_reported(tmp_path, capsys):
    paths = [_replay_report(tmp_path, f"old-r{i}", "old", "s") for i in (1, 2)]
    paths += [_replay_report(tmp_path, f"new-r{i}", "new", "t") for i in (1, 2)]
    assert _verdict(capsys, paths) == (
        "VERDICT: the two locks differ beyond what one lock differs from itself"
    )
