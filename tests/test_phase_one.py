"""The phase-one analysis on synthetic records whose answer is known (K-241).

What is proven here, on invented outcomes only: a known effect comes back, a null
effect gives an interval that contains zero, every seed is used, a censored episode is
restricted, an episode without a verdict stops the run, the split-card tasks leave the
sensitivity repeat, and a record that is not the declared set is refused.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import random
import shutil
import sqlite3
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import pytest

from synthetic_experiment import (
    CARDS,
    CEILING,
    FIRST_CARD,
    SECOND_CARD,
    SHORT,
    Outcome,
    experiment_sets,
    write_record,
)
from zihin import phase_one
from zihin.colab_environment import for_session
from zihin.declared import ACCEPTED_PATH_CHANGES, SPLIT_CARD_TASKS
from zihin.estimator import BASELINE, Episode, bootstrap_ci, paired
from zihin.phase_one import ALL, CARDED, DECLARED_SET, SPLIT, WITHOUT_SPLIT, NotAnalysable
from zihin.records import changed_files, path_verdicts, pre_experiment_passing_costs

REPOSITORY = Path(__file__).resolve().parents[1]
CONTROL = "irrelevant_retrieval"
TASKS = [*SPLIT_CARD_TASKS, *(f"t{n:02d}_1" for n in range(24))]
SHORT_OF_CARDS = TASKS[-1]
SETS = experiment_sets(TASKS, uncovered=["none_1"], unmatched=[SHORT_OF_CARDS])
GATE = {"passes": True, "passed": 7, "tasks": 25, "rate": 0.28, "minimum": 0.25}
ITERATIONS = 400


def _element(app, api, method) -> str:
    return f"{method} {app}.{api}"


def _read(path: Path, sets: dict = SETS, card_of=CARDS.get):
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return (
            phase_one.read(connection, sets, "dny", SHORT, card_of),
            phase_one.seen_in_accumulation(connection, "dny", _element),
        )
    finally:
        connection.close()


def _report(path: Path, sets: dict = SETS, gate: dict = GATE) -> dict:
    recorded, seen = _read(path, sets)
    return phase_one.analyse(recorded, sets, gate, seen, 20260819, ITERATIONS)


def _row(report: dict, contrast="Y-1", task_set=DECLARED_SET, ceiling=1.0, card=ALL) -> dict:
    [row] = [
        r
        for r in report["estimates"]
        if (r["contrast"], r["task_set"], r["ceiling"], r["card"])
        == (contrast, task_set, ceiling, card)
    ]
    return row


def _steady(effect: int = 0, control: int = 0):
    """Every episode passes; the arms differ from the baseline by a fixed count."""

    def outcome(task, condition, seed):
        base = 15 + TASKS.index(task) % 5 + seed if task in TASKS else 15
        return Outcome(base + {CARDED: effect, CONTROL: control}.get(condition, 0))

    return outcome


def _noisy(effect: float, seed: int):
    generator = random.Random(seed)
    level = {task: generator.randint(10, 24) for task in [*TASKS, "none_1"]}

    def outcome(task, condition, _):
        shift = effect if condition == CARDED else 0
        return Outcome(round(level[task] + shift + generator.gauss(0, 3)))

    return outcome


# --- the effect -------------------------------------------------------------------------


def test_a_known_effect_is_recovered_exactly(tmp_path) -> None:
    report = _report(write_record(tmp_path / "r.sqlite", SETS, _steady(effect=-4, control=-1)))
    row = _row(report)
    assert (row["tasks"], row["difference"], row["low"], row["high"]) == (26, -4.0, -4.0, -4.0)
    assert row["control_mean"] - row["treatment_mean"] == pytest.approx(4.0)
    assert _row(report, "Y-6.2")["difference"] == -3.0
    assert report["verdicts"]["Y-1"]["reading"] == "below zero"
    assert not report["escalation"]["fires"]


def test_a_known_effect_is_recovered_through_noise(tmp_path) -> None:
    row = _row(_report(write_record(tmp_path / "r.sqlite", SETS, _noisy(-5, seed=11))))
    assert row["high"] < 0
    assert row["difference"] == pytest.approx(-5, abs=1.5)


def test_a_null_effect_gives_an_interval_that_contains_zero(tmp_path) -> None:
    report = _report(write_record(tmp_path / "r.sqlite", SETS, _noisy(0, seed=12)))
    row = _row(report)
    assert row["low"] < 0 < row["high"]
    assert report["verdicts"]["Y-1"]["reading"] == "contains zero"
    assert "not supported" in report["verdicts"]["Y-1"]["verdict"]
    assert report["escalation"]["fires"]
    assert report["escalation"]["action_tasks_if_it_fires"] == [400, 557]


@pytest.mark.parametrize(
    ("effect", "said"),
    [
        (-4, "the interval is below zero;"),
        (0, "the interval contains zero;"),
        (3, "the interval is above zero;"),
    ],
)
def test_the_printed_reading_is_a_sentence(tmp_path, effect, said) -> None:
    printed = phase_one.render(
        _report(write_record(tmp_path / "r.sqlite", SETS, _steady(effect=effect)))
    )
    assert f"Y-1: {said}" in printed
    assert "is contains" not in printed


def test_an_effect_in_the_other_direction_is_not_support_and_does_not_escalate(tmp_path) -> None:
    report = _report(write_record(tmp_path / "r.sqlite", SETS, _steady(effect=3)))
    assert report["verdicts"]["Y-1"]["reading"] == "above zero"
    assert "not supported" in report["verdicts"]["Y-1"]["verdict"]
    assert not report["escalation"]["fires"]


@pytest.mark.parametrize("effect", [0, -5])
def test_the_interval_misses_the_true_effect_about_one_time_in_twenty(effect) -> None:
    """Over many experiments, because one interval is allowed to miss: the declared level
    is a rate. The first form of this test asked a single draw to hold the true value."""
    missed, runs = 0, 150
    for run in range(runs):
        generator = random.Random(run)
        episodes = [
            Episode(
                f"t{t}",
                condition,
                s,
                max(1, round(level + shift + generator.gauss(0, 4))),
                60,
                True,
            )
            for t in range(40)
            for level in [generator.randint(15, 30)]
            for condition, shift in ((CARDED, effect), (BASELINE, 0))
            for s in range(3)
        ]
        low, high = bootstrap_ci([d for _, d in paired(episodes, CARDED, BASELINE)], run, 200)
        missed += not low <= effect <= high
    assert 1 <= missed <= 0.12 * runs


@pytest.mark.parametrize(
    ("low", "high", "said"),
    [
        (-2, -0.1, "below zero"),
        (-2, 0, "contains zero"),
        (0, 2, "contains zero"),
        (-1, 1, "contains zero"),
        (0.1, 2, "above zero"),
    ],
)
def test_a_bound_on_zero_does_not_exclude_it(low, high, said) -> None:
    assert phase_one.reading(low, high) == said


# --- seeds, censoring, ceilings ---------------------------------------------------------


@pytest.mark.parametrize("moved", [0, 1, 2])
def test_each_of_the_three_seeds_reaches_the_estimate(tmp_path, moved) -> None:
    def outcome(task, condition, seed):
        return Outcome(20 - (6 if condition == CARDED and seed == moved else 0))

    assert _row(_report(write_record(tmp_path / "r.sqlite", SETS, outcome)))["difference"] == -2.0


def test_a_censored_episode_is_restricted_at_each_ceiling(tmp_path) -> None:
    """One carded seed of every task fails after 2 calls: it enters at 40, 60 and 80."""

    def outcome(task, condition, seed):
        failed = condition == CARDED and seed == 1
        return Outcome(2, passed=0) if failed else Outcome(10)

    report = _report(write_record(tmp_path / "r.sqlite", SETS, outcome))
    for ceiling, value in ((1.0, 40), (1.5, 60), (2.0, 80)):
        assert _row(report, ceiling=ceiling)["difference"] == pytest.approx((value - 10) / 3)
    [ranks] = [
        r
        for r in report["wilcoxon_uncensored"]
        if (r["contrast"], r["task_set"], r["card"]) == ("Y-1", DECLARED_SET, ALL)
    ]
    assert ranks["uncensored_tasks"] == 0 and ranks["p"] is None


def test_the_uncensored_test_reads_the_same_differences(tmp_path) -> None:
    def outcome(task, condition, seed):
        failed = task in TASKS[:20] and seed == 0 and condition == BASELINE
        return Outcome(30 if condition == BASELINE else 28, passed=int(not failed))

    report = _report(write_record(tmp_path / "r.sqlite", SETS, outcome))
    [ranks] = [
        r
        for r in report["wilcoxon_uncensored"]
        if (r["contrast"], r["task_set"], r["card"]) == ("Y-1", DECLARED_SET, ALL)
    ]
    assert (ranks["uncensored_tasks"], ranks["difference"]) == (6, -2.0)
    assert (ranks["positive_ranks"], ranks["negative_ranks"], ranks["p"]) == (0.0, 21.0, 2 / 64)


def test_the_ceiling_rule_reads_the_ceiling_rate_and_not_the_censoring_rate(tmp_path) -> None:
    def outcome(task, condition, seed):
        return Outcome(
            12, passed=0, termination="step_ceiling" if task == TASKS[2] else "no_progress"
        )

    report = _report(write_record(tmp_path / "r.sqlite", SETS, outcome))
    [row] = [
        r
        for r in report["rates"]
        if (r["scope"], r["condition"], r["card"]) == ("covered", BASELINE, ALL)
    ]
    assert row["censoring_rate"] == 1.0 and row["pass_rate"] == 0.0
    assert row["ceiling_hit_rate"] == pytest.approx(1 / 26, abs=1e-6)
    assert row["ceiling_hits_under_ten_percent"]


def test_the_diagnostic_ratio_counts_successful_calls_only(tmp_path) -> None:
    calls = (("app", "do", "POST", "200"), ("app", "do", "POST", "401"), ("app", "x", "GET", "200"))
    record = write_record(tmp_path / "r.sqlite", SETS, lambda *_: Outcome(10, actions=calls))
    [row] = [
        r
        for r in _report(record)["rates"]
        if (r["scope"], r["condition"], r["card"]) == ("covered", CARDED, ALL)
    ]
    assert (row["model_calls"], row["successful_api_calls"]) == (780, 156)
    assert row["calls_per_successful_api_call"] == 5.0


# --- what is refused --------------------------------------------------------------------


CELL = (TASKS[3], CARDED, 1)


def _refusal(path: Path, sets: dict = SETS, card_of=CARDS.get) -> str:
    with pytest.raises(NotAnalysable) as refused:
        _read(path, sets, card_of)
    return str(refused.value)


@pytest.mark.parametrize("how", ["null", "absent"])
def test_an_unreadable_verdict_stops_the_run_and_is_not_counted_as_censored(tmp_path, how) -> None:
    def outcome(task, condition, seed):
        return Outcome(9, passed=None if how == "null" and (task, condition, seed) == CELL else 1)

    said = _refusal(
        write_record(
            tmp_path / "r.sqlite", SETS, outcome, no_verdict_row=[CELL] if how == "absent" else []
        )
    )
    assert said == f"dny-{CARDED}-s1-{TASKS[3]}-{TASKS[3]}-{SHORT}: its verdict could not be read"


def test_a_missing_cell_stops_the_run(tmp_path) -> None:
    said = _refusal(write_record(tmp_path / "r.sqlite", SETS, _steady(), leave_out=[CELL]))
    assert said == f"missing: dny-{CARDED}-s1-{TASKS[3]}-{TASKS[3]}-{SHORT}"


def test_a_cell_the_design_does_not_hold_stops_the_run(tmp_path) -> None:
    """A carded arm on the task no card reaches: the count alone would look complete."""
    record = write_record(tmp_path / "r.sqlite", experiment_sets([*TASKS, "none_1"]), _steady())
    narrower = experiment_sets(TASKS, uncovered=["none_1"])
    assert "not planned: dny-skills_failures-s0-none_1" in _refusal(record, narrower)


def test_two_ceilings_on_one_task_stop_the_run(tmp_path) -> None:
    def outcome(task, condition, seed):
        return Outcome(9, ceiling=CEILING + int((task, condition, seed) == CELL))

    said = _refusal(write_record(tmp_path / "r.sqlite", SETS, outcome))
    assert said == f"{TASKS[3]}: its episodes carry 2 ceilings"


def test_a_volume_flag_that_is_not_the_declared_one_stops_the_run(tmp_path) -> None:
    record = write_record(tmp_path / "r.sqlite", SETS, _steady())
    said = _refusal(record, experiment_sets(TASKS, uncovered=["none_1"]))
    assert said.count("volume_matched") == 3 and SHORT_OF_CARDS in said


def test_a_session_without_a_measurement_stops_the_run(tmp_path) -> None:
    record = write_record(tmp_path / "r.sqlite", SETS, _steady())
    assert "no environment measurement for session second" in _refusal(
        record, card_of={"first": FIRST_CARD}.get
    )


@pytest.mark.parametrize("split", [(), (*SPLIT_CARD_TASKS, TASKS[4])])
def test_a_split_list_that_is_not_the_declared_one_stops_the_run(tmp_path, split) -> None:
    record = write_record(tmp_path / "r.sqlite", SETS, _steady(), split_tasks=split)
    assert "tasks split across cards" in _refusal(record)


# --- the task sets ----------------------------------------------------------------------


def test_the_split_card_tasks_leave_the_repeat_and_nothing_else_does(tmp_path) -> None:
    """The two tasks carry a large effect of their own, so leaving them out is visible."""

    def outcome(task, condition, seed):
        effect = -13 if task in SPLIT_CARD_TASKS else -1
        return Outcome(20 + (effect if condition == CARDED else 0))

    report = _report(write_record(tmp_path / "r.sqlite", SETS, outcome))
    everything, without = _row(report), _row(report, task_set=WITHOUT_SPLIT)
    assert (everything["tasks"], without["tasks"]) == (26, 24)
    assert without["difference"] == -1.0
    assert everything["difference"] == pytest.approx((24 * -1 + 2 * -13) / 26, abs=1e-6)
    assert _row(report, card=SPLIT)["difference"] == -13.0
    assert report["excluded"]["from the sensitivity repeat"] == sorted(SPLIT_CARD_TASKS)


def test_two_readings_that_differ_are_both_reported(tmp_path) -> None:
    """Without the two tasks the arms are equal; with them the interval can exclude zero."""

    def outcome(task, condition, seed):
        effect = 0 if task not in SPLIT_CARD_TASKS else -15
        return Outcome(20 + (effect if condition == CARDED else 0))

    found = _report(write_record(tmp_path / "r.sqlite", SETS, outcome))["verdicts"]["Y-1"]
    assert found["reading_without_the_split_card_tasks"] == "contains zero"
    assert found["readings_agree"] == (found["reading"] == "contains zero")


def test_the_unmatched_task_is_in_y1_and_out_of_every_reading_of_the_control(tmp_path) -> None:
    def outcome(task, condition, seed):
        return Outcome(39 if task == SHORT_OF_CARDS and condition == CONTROL else 20)

    report = _report(write_record(tmp_path / "r.sqlite", SETS, outcome))
    assert (_row(report)["tasks"], _row(report, "Y-6.2")["tasks"]) == (26, 25)
    assert _row(report, "Y-6.2")["difference"] == 0.0
    control = [r for r in report["directional"] if r["comparison"].startswith(CONTROL)]
    assert (control[0]["tasks"], control[0]["difference"]) == (25, 0.0)
    assert SHORT_OF_CARDS in report["excluded"]["from Y-6.2"]


def test_the_subtractive_control_is_the_content_contrast(tmp_path) -> None:
    """(carded - baseline) - (control - baseline): the baseline cancels on every task."""
    recorded, _ = _read(write_record(tmp_path / "r.sqlite", SETS, _noisy(-2, seed=4)))
    episodes = [r.episode for r in recorded]
    gain, volume = (dict(paired(episodes, arm, BASELINE)) for arm in (CARDED, CONTROL))
    content = dict(paired(episodes, CARDED, CONTROL))
    assert {t: gain[t] - volume[t] for t in content} == content
    assert any(value != 0 for value in volume.values())


# --- directional reports and the card column --------------------------------------------


def test_the_directional_reports_carry_no_interval_and_no_verdict(tmp_path) -> None:
    report = _report(write_record(tmp_path / "r.sqlite", SETS, _steady(effect=-4, control=-2)))
    for row in report["directional"]:
        assert set(row) == {"comparison", "card", "tasks", "difference", "direction"}
    assert set(report["verdicts"]) == {"Y-1", "Y-6.2"}
    text = json.dumps(report["directional"])
    for word in ("ratio", "verdict", "confirmed", "fires", "interval"):
        assert word not in text, word


def test_a_task_is_seen_when_a_baseline_sequence_is_in_the_accumulation_record(tmp_path) -> None:
    known = (("app", "login", "POST", "200"), ("app", "list", "GET", "200"))
    longer = (*known, ("app", "send", "POST", "200"))

    def outcome(task, condition, seed):
        # The whole sequence, on one seed of the baseline.
        if task == TASKS[5] and condition == BASELINE and seed == 2:
            return Outcome(12, actions=known)
        # A longer one that begins the same, and the same one on a carded arm.
        if task == TASKS[6] or (task == TASKS[7] and condition == CARDED):
            return Outcome(12, actions=longer if task == TASKS[6] else known)
        # Nothing called at all.
        return Outcome(12, actions=() if task == TASKS[8] else (("app", "own", "GET", "200"),))

    record = write_record(
        tmp_path / "r.sqlite",
        SETS,
        outcome,
        accumulated=[Outcome(5, actions=known), Outcome(5, actions=())],
    )
    report = _report(record)
    assert report["seen_tasks"] == [TASKS[5]]
    assert report["accumulation_episodes_compared_with"] == 1
    by_name = {
        r["comparison"].split(", ")[1]: r["tasks"]
        for r in report["directional"]
        if ", " in r["comparison"] and r["card"] == ALL and CARDED in r["comparison"]
    }
    assert by_name == {"seen tasks": 1, "unseen tasks": 25}


def test_the_split_reads_the_route_template_and_no_argument(tmp_path) -> None:
    """Two concrete paths of one route are one symbol, by the compiler's own resolver."""
    element = _script().action_element
    first = element("venmo", "transactions/17", "GET")
    assert (
        first
        == element("venmo", "transactions/29", "GET")
        != element("venmo", "transactions", "GET")
    )
    record = write_record(tmp_path / "r.sqlite", SETS, _steady())
    db = sqlite3.connect(record)
    with db:
        db.execute("DROP TRIGGER actions_no_update")
        db.execute("UPDATE actions SET raw_parameters = 'not json'")
    db.close()
    _, (seen, compared_with) = _read(record)
    assert (seen, compared_with) == (set(), 1)


def test_a_record_without_the_accumulation_run_is_refused(tmp_path) -> None:
    record = write_record(tmp_path / "r.sqlite", SETS, _steady(), accumulated=[])
    with pytest.raises(NotAnalysable, match="every task would look unseen"):
        _read(record)


def test_every_table_carries_the_card_and_the_cards_add_up(tmp_path) -> None:
    report = _report(write_record(tmp_path / "r.sqlite", SETS, _steady(effect=-1)))
    for name, _ in phase_one.TABLES:
        assert report[name], name
        assert all("card" in row for row in report[name]), name
    rows = [
        r
        for r in report["estimates"]
        if (r["contrast"], r["task_set"], r["ceiling"]) == ("Y-1", DECLARED_SET, 1.0)
    ]
    counts = {r["card"]: r["tasks"] for r in rows}
    assert set(counts) == {ALL, FIRST_CARD, SECOND_CARD, SPLIT}
    assert counts[ALL] == sum(n for card, n in counts.items() if card != ALL)
    assert [r["low"] is None for r in rows] == [r["card"] != ALL for r in rows]


def test_the_session_join_gives_the_cards_of_the_ledger() -> None:
    """The thirteen driver sessions of K-239, through the committed measurements."""
    directory = REPOSITORY / "results/colab-ortam"
    cards = {
        "20261123T160452Z-c6aa2a21": "A100-SXM4-80GB",
        "20261129T211909Z-56a66f72": "A100-SXM4-80GB",
        "20261201T070244Z-b7f52387": "RTX PRO 6000",
        "20261215T173246Z-e5e7ff10": "A100-SXM4-40GB",
        "20261215T233006Z-cc41ff73": "RTX PRO 6000",
        "20261216T112103Z-7a765082": "A100-SXM4-40GB",
        "20261224T191153Z-9985ca28": "RTX PRO 6000",
        "20261224T203934Z-9985ca28": "RTX PRO 6000",
        "20261225T060243Z-d3c46b3b": "A100-SXM4-40GB",
        "20261225T124038Z-72de03fe": "A100-SXM4-40GB",
        "20261227T155501Z-4c465fd8": "A100-SXM4-40GB",
        "20261227T204854Z-c542c196": "A100-SXM4-40GB",
        "20261228T093010Z-c542c196": "A100-SXM4-40GB",
    }
    for session, card in cards.items():
        assert card in for_session(session, directory)["gpu"]["name"], session


# --- the prerequisite gate --------------------------------------------------------------


def test_the_gate_passes_on_the_measurement_before_the_experiment() -> None:
    gate = phase_one.prerequisite_gate("qwen2.5-coder:32b-instruct-q4_K_M")
    assert (gate["passed"], gate["tasks"], gate["rate"], gate["minimum"]) == (7, 25, 0.28, 0.25)
    assert gate["passes"]


def test_no_gate_task_is_an_experiment_task_but_every_scenario_is_shared() -> None:
    """S-101 cites these: zero by task id, and all 22 scenarios by the id's first part."""
    gate = phase_one.prerequisite_gate("qwen2.5-coder:32b-instruct-q4_K_M")
    assert gate["tasks_shared_with_the_experiment"] == []
    assert gate["scenarios"] == gate["scenarios_shared_with_the_experiment"] == 22
    assert gate["experiment_tasks_of_a_shared_scenario"] == 34


def test_a_gate_that_does_not_pass_reports_nothing(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(phase_one, "PREREQUISITE_MINIMUM_RATE", Fraction(29, 100))
    gate = phase_one.prerequisite_gate("qwen2.5-coder:32b-instruct-q4_K_M")
    assert not gate["passes"]
    record = write_record(tmp_path / "r.sqlite", SETS, _steady(effect=-4))
    with pytest.raises(NotAnalysable, match="no mechanism result is reported"):
        _report(record, gate=gate)


# --- pooling ----------------------------------------------------------------------------


def _script():
    path = REPOSITORY / "scripts/analyze_experiment.py"
    spec = importlib.util.spec_from_file_location("analyze_experiment", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["analyze_experiment"] = module
    spec.loader.exec_module(module)
    return module


def test_the_declared_pair_pools_and_another_content_does_not(monkeypatch) -> None:
    analysis = _script()
    entry = ACCEPTED_PATH_CHANGES[0]
    blobs = {("first", entry.path): entry.first, ("fixed", entry.path): entry.accepted}
    monkeypatch.setattr(
        "zihin.records.blob_at", lambda commit, path: blobs.get((commit, path), "x")
    )
    monkeypatch.setattr(analysis, "changed_files", lambda a, b: ([entry.path], [entry.path]))
    assert analysis.undeclared_changes("first", "fixed") == []
    assert analysis.undeclared_changes("first", "other") == [entry.path]
    rows = [(1, 1, "first"), (2, 2, "fixed"), (3, 2, "first")]
    assert analysis.comparability(rows, analysis.undeclared_changes)["poolable"]
    rows.append((4, 3, "other"))
    assert not analysis.comparability(rows, analysis.undeclared_changes)["poolable"]


def test_every_session_of_phase_one_ran_on_code_that_pools() -> None:
    """From the commits the environment measurements name; the record is not opened."""
    commits = {
        json.loads(path.read_text(encoding="utf-8"))["commit"]
        for path in (REPOSITORY / "results/colab-ortam").glob("*.json")
    }
    first = "5335818957a882d11cdfd3aaa5295c683556fad9"
    known = [
        subprocess.run(["git", "cat-file", "-e", commit], cwd=REPOSITORY, capture_output=True)
        for commit in (first, *commits)
    ]
    if any(done.returncode for done in known):
        pytest.skip(
            "no git history here: the commits phase 1's sessions ran on are not in this checkout"
        )
    assert commits
    for commit in commits:
        changed = changed_files(first, commit)[1]
        verdicts = path_verdicts(first, commit, changed, ACCEPTED_PATH_CHANGES)
        assert all(decision for *_, decision in verdicts), (commit, verdicts)


def test_the_setup_simulations_do_not_read_the_experiment(tmp_path) -> None:
    """Only the accumulation episode is left: the experiment's own are not a calibration."""
    record = write_record(
        tmp_path / "r.sqlite", SETS, _steady(effect=-4), accumulated=[Outcome(17)]
    )
    db = sqlite3.connect(record)
    with db:
        db.execute("PRAGMA foreign_keys = OFF")
        row = db.execute("SELECT * FROM episodes LIMIT 1").fetchone()
        names = [c[1] for c in db.execute("PRAGMA table_info(episodes)")]
        preflight = {**dict(zip(names, row, strict=True)), "episode_id": 99999}
        preflight |= {"run_id": "dnyk-onkontrol-x-32b", "total_model_calls": 99}
        marks = ", ".join("?" * len(names))
        db.execute(f"INSERT INTO episodes VALUES ({marks})", [preflight[n] for n in names])
        db.execute("INSERT INTO verifier_results (episode_id, passed) VALUES (99999, 1)")
    db.close()
    assert pre_experiment_passing_costs([record, tmp_path / "absent.sqlite"]) == [17]


# --- the command ------------------------------------------------------------------------


@pytest.fixture
def command(tmp_path, monkeypatch):
    """`analyze_experiment.py --confirmatory` on a repository of its own."""
    analysis = _script()
    results = tmp_path / "results"
    results.mkdir()
    for name in ("stratum-rates.json", "b32c-taramasi.json", "experiment-order.json"):
        shutil.copy(REPOSITORY / "results" / name, results / name)
    record = write_record(results / "zihin-3.sqlite", SETS, _steady(effect=-4, control=-1))
    monkeypatch.setattr(analysis, "REPOSITORY", tmp_path)
    monkeypatch.setattr(analysis, "load_sets", lambda: SETS)
    monkeypatch.setattr(analysis, "load_config", lambda: (20260819, ITERATIONS))
    monkeypatch.setattr(analysis, "card_of_session", CARDS.get)
    monkeypatch.setattr(analysis, "uncommitted_paths", list)
    monkeypatch.setattr(analysis, "current_commit", lambda: "d" * 40)
    monkeypatch.setattr(analysis, "changed_files", lambda a, b: ([], []))
    monkeypatch.setattr(analysis, "action_element", _element)
    monkeypatch.setattr(
        analysis, "PHASE_ONE_RECORD_SHA256", hashlib.sha256(record.read_bytes()).hexdigest()
    )
    monkeypatch.setattr("sys.argv", ["analyze_experiment.py", "--confirmatory"])
    return analysis, tmp_path


def test_the_command_writes_the_result_once(command, capsys) -> None:
    analysis, root = command
    analysis.main()
    said = capsys.readouterr().out
    result = json.loads((root / analysis.RESULT).read_text(encoding="utf-8"))
    assert _row(result)["difference"] == -4.0
    assert result["inputs"]["episodes"] == SETS["phase_one"]["episodes"] == 237
    assert result["inputs"]["bootstrap_seed"] == 20260819
    assert "Y-1: the interval is below zero" in said and "does not fire" in said
    with pytest.raises(SystemExit, match="read once"):
        analysis.main()


def test_the_command_refuses_an_incomplete_set_and_says_nothing_else(command, capsys) -> None:
    analysis, root = command
    (root / "results/zihin-3.sqlite").unlink()
    write_record(root / "results/zihin-3.sqlite", SETS, _steady(effect=-4), leave_out=[CELL])
    with pytest.raises(SystemExit) as stopped:
        analysis.main()
    assert "REFUSED: the full set is not written" in str(stopped.value)
    said = capsys.readouterr().out
    assert "episodes       : 236 of 237" in said
    for forbidden in ("pass", "call", "baseline", "skills", "irrelevant", "interval"):
        assert forbidden not in said.lower(), forbidden
    assert not (root / analysis.RESULT).exists()


def test_the_command_refuses_a_dirty_tree(command, monkeypatch) -> None:
    analysis, root = command
    monkeypatch.setattr(analysis, "uncommitted_paths", lambda: ["src/zihin/estimator.py"])
    with pytest.raises(SystemExit, match="estimator.py"):
        analysis.main()
    assert not (root / analysis.RESULT).exists()


def test_the_command_refuses_another_record(command, monkeypatch) -> None:
    analysis, root = command
    monkeypatch.setattr(analysis, "PHASE_ONE_RECORD_SHA256", "0" * 64)
    with pytest.raises(SystemExit, match="not the ingested one"):
        analysis.main()
    assert not (root / analysis.RESULT).exists()


def test_the_command_refuses_slices_that_do_not_pool(command, monkeypatch) -> None:
    analysis, root = command
    monkeypatch.setattr(
        analysis,
        "comparability",
        lambda rows, between: {
            "groups": [[], ["src/zihin/slots.py"]],
            "breaks": ["slices 1 and 2"],
            "poolable": False,
        },
    )
    with pytest.raises(SystemExit, match="do not pool"):
        analysis.main()
    assert not (root / analysis.RESULT).exists()


def test_an_unreadable_verdict_reaches_the_command_as_a_refusal(command, monkeypatch) -> None:
    analysis, root = command
    path = root / "results/zihin-3.sqlite"
    path.unlink()

    def outcome(task, condition, seed):
        return Outcome(9, passed=None if (task, condition, seed) == CELL else 1)

    write_record(path, SETS, outcome)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    monkeypatch.setattr(analysis, "PHASE_ONE_RECORD_SHA256", digest)
    with pytest.raises(SystemExit, match="no number was computed"):
        analysis.main()
    assert not (root / analysis.RESULT).exists()
