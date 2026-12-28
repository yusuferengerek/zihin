"""The phase-one analysis the preregistration binds, on the finished record (K-241).

`scripts/analyze_experiment.py --confirmatory` is its only caller. The module reads the
experiment's episodes, refuses a record the declarations are not defined on, and
returns one report. Nothing in it chooses: each rule names the text it comes from.

**What gives a verdict.** `Y-1`, read on the 103 covered tasks, and the second branch of
`Y-6`, read on the 101 tasks whose control arm matched the carded arm's volume (A.7,
K-188). Everything else in the report is descriptive and says so: the irrelevant arm
against the baseline, the seen and unseen tasks, the rates, the slices, the cards.

**What is refused before any number is computed.** A missing, extra or repeated cell; an
episode whose verdict could not be read (K-53: it is a measurement fault and may not be
swallowed by the censoring count); a count or a ceiling that is absent; two ceilings on
one task; a `volume_matched` flag that disagrees with the declared sets; a session with
no environment measurement; and a list of tasks split across cards that is not the
declared one. A refusal names cells. It never says how an episode ended.

**The card is a column of every table** (A.2's addendum of 12 December 2026), read from
the environment measurement of the session that ran the episode. A row whose card is
`all` pools the cards; `split` is a task whose cells ran on two of them.
"""

from __future__ import annotations

import json
import pathlib
import sqlite3
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from zihin.declared import (
    ACCUMULATION_RUN,
    CEILING_HIT_LIMIT,
    COVERAGE_MINIMUM,
    ESCALATION_TASKS,
    PREREQUISITE_MINIMUM_RATE,
    SPLIT_CARD_TASKS,
)
from zihin.estimator import (
    BASELINE,
    CEILINGS,
    IRRELEVANT,
    Episode,
    arm_means,
    bootstrap_ci,
    mean,
    paired,
    signed_rank,
    solved_by_both,
    uncensored,
)
from zihin.experiment import ANALYSES, PHASE_ONE, episodes_of, load_order, run_identity

REPOSITORY = pathlib.Path(__file__).resolve().parents[2]
CARDED = "skills_failures"
# Phase 1 answers these two; `Y-4`, `Y-5` and the second reading of `Y-6.2` need the
# conditions of phase 2.
CONTRASTS = ("Y-1", "Y-6.2")
ALL, SPLIT = "all", "split"
DECLARED_SET, WITHOUT_SPLIT = "declared set", "without the split-card tasks"
GATE_RATES = "results/stratum-rates.json"
GATE_SCAN = "results/b32c-taramasi.json"


class NotAnalysable(RuntimeError):
    """The record is not one the declared analysis is defined on."""

    def __init__(self, problems: list[str]):
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class Recorded:
    """One experiment episode: what the estimator needs, and where it ran."""

    episode: Episode
    episode_id: int
    slice: int
    card: str
    termination: str
    successful_api_calls: int


# --- the prerequisite gate (A.6) ------------------------------------------------


def prerequisite_gate(model: str, root: pathlib.Path = REPOSITORY) -> dict[str, Any]:
    """A.6's gate, read on the measurement made before the experiment.

    Never on the experiment's own baseline: a gate read on the episodes it admits would
    let the result decide whether the result is reported (K-58). The tasks are compared
    with the experiment's by id, and by the scenario the id begins with.
    """
    rates = json.loads((root / GATE_RATES).read_text(encoding="utf-8"))
    rows = [row for row in rates["runs"] if model.startswith(row["run"])]
    if len(rows) != 1:
        raise NotAnalysable([f"{GATE_RATES} holds {len(rows)} runs of {model}, not one"])
    scan = json.loads((root / GATE_SCAN).read_text(encoding="utf-8"))
    tasks = {row["task"] for row in scan["episodes_with_steps"]} - set(rates["answer_task_ids"])
    if len(tasks) != rows[0]["action_total"]:
        raise NotAnalysable([f"{GATE_SCAN} and {GATE_RATES} disagree on the gate's tasks"])
    order = set(load_order(root)["order"])
    scenarios = {_scenario(task) for task in tasks}
    rate = Fraction(rows[0]["action_passed"], rows[0]["action_total"])
    return {
        "measured_in": GATE_RATES,
        "passed": rows[0]["action_passed"],
        "tasks": rows[0]["action_total"],
        "rate": _number(rate),
        "minimum": _number(PREREQUISITE_MINIMUM_RATE),
        "passes": rate >= PREREQUISITE_MINIMUM_RATE,
        "tasks_shared_with_the_experiment": sorted(tasks & order),
        "scenarios": len(scenarios),
        "scenarios_shared_with_the_experiment": len(scenarios & {_scenario(t) for t in order}),
        "experiment_tasks_of_a_shared_scenario": sum(_scenario(t) in scenarios for t in order),
    }


def _scenario(task: str) -> str:
    """AppWorld writes `<scenario>_<variant>`: the variants of one scenario share a template."""
    return task.rsplit("_", 1)[0]


# --- reading the record -----------------------------------------------------------


def read(
    connection: sqlite3.Connection,
    sets: dict,
    prefix: str,
    short: str,
    card_of: Callable[[str], str | None],
) -> list[Recorded]:
    """Every planned episode, or `NotAnalysable` with everything that is wrong at once."""
    planned = {
        run_identity(prefix, condition, seed, task, short): (task, condition, seed)
        for task, slots in sets["per_task"].items()
        for condition, seed in episodes_of(
            task, slots[CARDED]["covered"], sets["phase_one"]["seeds"]
        )
    }
    successes = dict(
        connection.execute(
            "SELECT s.episode_id, COUNT(*) FROM actions a JOIN steps s ON s.step_id = a.step_id "
            "JOIN episodes e ON e.episode_id = s.episode_id WHERE e.run_id LIKE ? "
            "AND a.result_status = '200' AND COALESCE(a.error_class, '') = '' "
            "GROUP BY s.episode_id",
            (prefix + "-%",),
        ).fetchall()
    )
    rows = connection.execute(
        "SELECT e.episode_id, e.run_id, e.task_id, e.condition, e.step_ceiling, "
        "e.termination_reason, e.total_model_calls, v.passed, x.slice, x.session_id, "
        "x.volume_matched FROM episodes e "
        "LEFT JOIN verifier_results v ON v.episode_id = e.episode_id "
        "LEFT JOIN experiment_episodes x ON x.episode_id = e.episode_id "
        "WHERE e.run_id LIKE ? ORDER BY e.episode_id",
        (prefix + "-%",),
    ).fetchall()

    problems: list[str] = []
    written = Counter(row[1] for row in rows)
    problems += [f"missing: {run}" for run in planned if run not in written]
    problems += [f"not planned: {run}" for run in written if run not in planned]
    problems += [f"written {n} times: {run}" for run, n in written.items() if n > 1]
    unmatched = sets["volume_not_matched"][IRRELEVANT]
    ceilings: dict[str, set[int]] = {}
    cards: dict[str, str | None] = {}
    recorded = []
    for row in rows:
        (episode_id, run, task, condition, ceiling, termination, calls, passed) = row[:8]
        slice_number, session, volume_matched = row[8:]
        cell = planned.get(run)
        if cell is None:
            continue
        found = []
        if (task, condition) != cell[:2]:
            found.append(f"its columns say {task}, {condition}")
        if passed is None:
            found.append("its verdict could not be read")
        if calls is None or calls < 0:
            found.append("no model-call count")
        if ceiling is None or ceiling < 1:
            found.append("no step ceiling")
        if slice_number is None or session is None:
            found.append("no experiment row")
        else:
            if session not in cards:
                cards[session] = card_of(session)
            if cards[session] is None:
                found.append(f"no environment measurement for session {session}")
            wanted = None if condition == BASELINE else 1
            if condition == IRRELEVANT and task in unmatched:
                wanted = 0
            if volume_matched != wanted:
                found.append("its volume_matched flag is not the declared sets'")
        problems += [f"{run}: {line}" for line in found]
        if found:
            continue
        ceilings.setdefault(task, set()).add(ceiling)
        recorded.append(
            Recorded(
                Episode(task, condition, cell[2], calls, ceiling, bool(passed)),
                episode_id,
                slice_number,
                str(cards[session]),
                termination or "not recorded",
                successes.get(episode_id, 0),
            )
        )
    problems += [
        f"{t}: its episodes carry {len(c)} ceilings" for t, c in ceilings.items() if c - {min(c)}
    ]
    if not problems:
        split = sorted(task for task, card in card_of_task(recorded).items() if card == SPLIT)
        if split != sorted(SPLIT_CARD_TASKS):
            problems.append(
                f"tasks split across cards: the record gives {split}, the declared list is "
                f"{sorted(SPLIT_CARD_TASKS)}"
            )
    if problems:
        raise NotAnalysable(problems)
    return recorded


def card_of_task(recorded: Iterable[Recorded]) -> dict[str, str]:
    """The card every cell of the task ran on, or `split`."""
    cards: dict[str, set[str]] = {}
    for row in recorded:
        cards.setdefault(row.episode.task, set()).add(row.card)
    return {task: next(iter(found)) if len(found) == 1 else SPLIT for task, found in cards.items()}


# --- the seen and unseen tasks (A.7, directional) ---------------------------------


def seen_in_accumulation(
    connection: sqlite3.Connection,
    prefix: str,
    element: Callable[[str, str, str | None], str],
) -> tuple[set[str], int]:
    """The tasks whose action sequence the accumulation record already holds.

    A.7: an exact match on the normalised action sequence. The normal form is the skill
    compiler's own alphabet, method and route template, so two calls that differ only in
    an argument are the same action, and the arguments are not read. An evaluation task
    has no published reference solution (S-02), so its sequence is read from its baseline
    episodes, the arm no card reached. A task is seen when one of them equals an
    accumulation episode from end to end. An episode that called nothing has no sequence
    and matches nothing.

    Returns the seen tasks and the number of accumulation episodes compared with.
    """

    def sequences(where: str, *values: str) -> list[tuple[str, tuple[str, ...]]]:
        calls: dict[int, list[str]] = {}
        task_of: dict[int, str] = {}
        for episode, task, app, api, method in connection.execute(
            "SELECT e.episode_id, e.task_id, a.app, a.api, a.http_method "
            "FROM episodes e JOIN steps s ON s.episode_id = e.episode_id "
            f"JOIN actions a ON a.step_id = s.step_id WHERE {where} "
            "ORDER BY e.episode_id, s.step_index, a.action_index",
            values,
        ):
            task_of[episode] = task
            calls.setdefault(episode, []).append(element(app, api, method))
        return [(task_of[episode], tuple(found)) for episode, found in calls.items()]

    accumulated = sequences("e.run_id LIKE ? AND e.split = 'train'", ACCUMULATION_RUN + "-%")
    if not accumulated:
        raise NotAnalysable(
            [f"the record holds no {ACCUMULATION_RUN} episode; every task would look unseen"]
        )
    known = {sequence for _, sequence in accumulated}
    own = sequences("e.run_id LIKE ? AND e.condition = ?", prefix + "-%", BASELINE)
    return {task for task, sequence in own if sequence in known}, len(accumulated)


# --- the report ---------------------------------------------------------------------


def _number(value: Fraction | float | None) -> float | None:
    return None if value is None else round(float(value), 6)


def reading(low: float, high: float) -> str:
    """Where a two-sided interval stands against zero. A bound on zero does not exclude it."""
    if high < 0:
        return "below zero"
    return "above zero" if low > 0 else "contains zero"


VERDICTS = {
    "Y-1": {
        "below zero": "the falsifying observation did not occur: the mechanisms' arm needs "
        "fewer model calls",
        "contains zero": "the hypothesis is not supported: the difference is not "
        "distinguishable from zero",
        "above zero": "the hypothesis is not supported: the difference is in the other direction",
    },
    "Y-6.2": {
        "below zero": "the content is told apart from the volume: the carded arm needs fewer "
        "calls than the control that carries as much",
        "contains zero": "the content is not told apart from the volume",
        "above zero": "the control that carries as much needs fewer calls than the carded arm",
    },
}


def _groups(tasks: Iterable[str], cards: dict[str, str]) -> list[tuple[str, set[str]]]:
    """The pooled row and then one row for each card, in a fixed order."""
    tasks = set(tasks)
    names = sorted({cards[task] for task in tasks} - {SPLIT})
    names += [SPLIT] if any(cards[task] == SPLIT for task in tasks) else []
    return [(ALL, tasks), *((name, {t for t in tasks if cards[t] == name}) for name in names)]


def _task_sets(contrast: str, sets: dict) -> list[tuple[str, set[str]]]:
    declared = set(sets["sets"][contrast]["task_ids"])
    return [(DECLARED_SET, declared), (WITHOUT_SPLIT, declared - set(SPLIT_CARD_TASKS))]


def estimates(
    episodes: list[Episode], sets: dict, cards: dict[str, str], seed: int, iterations: int
) -> list[dict[str, Any]]:
    """A.3's primary estimate and its repeats, on both confirmatory contrasts."""
    rows = []
    for contrast in CONTRASTS:
        treatment, control = ANALYSES[contrast]
        for set_name, tasks in _task_sets(contrast, sets):
            for multiplier in CEILINGS:
                difference = dict(paired(episodes, treatment, control, multiplier))
                if tasks - set(difference):
                    raise NotAnalysable(
                        [f"{contrast}: {sorted(tasks - set(difference))} not paired"]
                    )
                arms = [arm_means(episodes, arm, multiplier) for arm in (treatment, control)]
                for card, group in _groups(tasks, cards):
                    ordered = sorted(group)
                    values = [difference[task] for task in ordered]
                    # Only the pooled row is an estimate the plan declares an interval
                    # for; a row for one card says where the tasks ran.
                    low, high = (
                        bootstrap_ci(values, seed, iterations) if card == ALL else (None, None)
                    )
                    rows.append(
                        {
                            "contrast": contrast,
                            "treatment": treatment,
                            "control": control,
                            "task_set": set_name,
                            "ceiling": _number(multiplier),
                            "card": card,
                            "tasks": len(ordered),
                            "treatment_mean": _number(mean([arms[0][t] for t in ordered])),
                            "control_mean": _number(mean([arms[1][t] for t in ordered])),
                            "difference": _number(mean(values)),
                            "low": _number(low),
                            "high": _number(high),
                        }
                    )
    return rows


def signed_ranks(
    episodes: list[Episode], sets: dict, cards: dict[str, str]
) -> list[dict[str, Any]]:
    """Wilcoxon on the uncensored subset, A.3's robustness check."""
    rows = []
    for contrast in CONTRASTS:
        subset = dict(uncensored(episodes, *ANALYSES[contrast]))
        for set_name, tasks in _task_sets(contrast, sets):
            for card, group in _groups(tasks, cards):
                values = [subset[task] for task in sorted(group) if task in subset]
                test = signed_rank(values) if card == ALL else None
                rows.append(
                    {
                        "contrast": contrast,
                        "task_set": set_name,
                        "card": card,
                        "tasks": len(group),
                        "uncensored_tasks": len(values),
                        "difference": _number(mean(values)) if values else None,
                        "zeros": test.zeros if test else None,
                        "positive_ranks": test.positive if test else None,
                        "negative_ranks": test.negative if test else None,
                        "p": test.p if test else None,
                    }
                )
    return rows


def _directional(name: str, difference: dict[str, Fraction], groups) -> list[dict[str, Any]]:
    """A mean difference and its sign: no interval, no ratio and no verdict (A.7)."""
    rows = []
    for card, group in groups:
        value = mean([difference[task] for task in sorted(group)])
        sign = "fewer calls" if value < 0 else "more calls" if value > 0 else "no difference"
        rows.append(
            {
                "comparison": name,
                "card": card,
                "tasks": len(group),
                "difference": _number(value),
                "direction": sign,
            }
        )
    return rows


def rates(recorded: list[Recorded], covered: set[str]) -> list[dict[str, Any]]:
    """The two rates A.3 forbids conflating, the endings, and A.5's diagnostic ratio.

    The baseline's pass rate is here and only here. It describes the experiment; it is
    not A.6's gate, which was read before the experiment (A.6's addendum of 28 December).
    """
    rows = []
    cards = card_of_task(recorded)
    for scope, tasks in (
        ("covered", covered),
        ("not covered", {r.episode.task for r in recorded} - covered),
    ):
        for condition in PHASE_ONE:
            for card, group in _groups(tasks, cards) if tasks else []:
                own = [
                    r
                    for r in recorded
                    if r.episode.condition == condition and r.episode.task in group
                ]
                if not own:
                    continue
                endings = Counter(r.termination for r in own)
                passed = sum(r.episode.passed for r in own)
                hit = Fraction(endings["step_ceiling"], len(own))
                calls = sum(r.episode.model_calls for r in own)
                successful = sum(r.successful_api_calls for r in own)
                rows.append(
                    {
                        "scope": scope,
                        "condition": condition,
                        "card": card,
                        "episodes": len(own),
                        "pass_rate": _number(Fraction(passed, len(own))),
                        "censoring_rate": _number(1 - Fraction(passed, len(own))),
                        "ceiling_hit_rate": _number(hit),
                        "ceiling_hits_under_ten_percent": hit < CEILING_HIT_LIMIT,
                        "endings": dict(sorted(endings.items())),
                        "model_calls": calls,
                        "successful_api_calls": successful,
                        "calls_per_successful_api_call": (
                            _number(Fraction(calls, successful)) if successful else None
                        ),
                    }
                )
    return rows


def by_slice(
    recorded: list[Recorded], difference: dict[str, Fraction], cards: dict[str, str]
) -> list[dict[str, Any]]:
    """The slice effect, looked at only after the full set (A.7), descriptive."""
    slice_of = {r.episode.task: r.slice for r in recorded}
    rows = []
    for number in sorted(set(slice_of.values())):
        tasks = {task for task in difference if slice_of[task] == number}
        for card, group in _groups(tasks, cards) if tasks else []:
            value = mean([difference[task] for task in sorted(group)])
            rows.append(
                {"slice": number, "card": card, "tasks": len(group), "difference": _number(value)}
            )
    return rows


def analyse(
    recorded: list[Recorded],
    sets: dict,
    gate: dict[str, Any],
    seen: tuple[set[str], int],
    seed: int,
    iterations: int,
) -> dict[str, Any]:
    """The whole report. The gate comes first: under it nothing else is reported (A.6)."""
    if not gate["passes"]:
        raise NotAnalysable(
            [
                f"the prerequisite gate did not pass: {gate['passed']}/{gate['tasks']} is under "
                f"{gate['minimum']}. The hypothesis was not tested and no mechanism result is "
                "reported (A.6)"
            ]
        )
    episodes = [row.episode for row in recorded]
    cards = card_of_task(recorded)
    covered = set(sets["sets"]["Y-1"]["task_ids"])
    matched = set(sets["sets"]["Y-6.2"]["task_ids"])
    primary = estimates(episodes, sets, cards, seed, iterations)
    headline = {
        (row["contrast"], row["task_set"], row["ceiling"]): reading(row["low"], row["high"])
        for row in primary
        if row["card"] == ALL
    }

    gain = {t: d for t, d in paired(episodes, CARDED, BASELINE) if t in covered}
    volume = {t: d for t, d in paired(episodes, IRRELEVANT, BASELINE) if t in matched}
    content = {t: d for t, d in paired(episodes, CARDED, IRRELEVANT) if t in matched}
    # A.4 defines the mechanism's effect as its gain less the control's gain, by task. The
    # baseline cancels, so that is `Y-6.2`'s own difference and not a second number.
    if any(gain[task] - volume[task] != content[task] for task in matched):
        raise NotAnalysable(["the subtractive control is not the Y-6.2 difference"])

    seen_tasks, compared_with = seen
    directional = _directional(
        "irrelevant_retrieval - baseline, volume-matched tasks", volume, _groups(matched, cards)
    )
    for name, tasks in (("seen", covered & seen_tasks), ("unseen", covered - seen_tasks)):
        label = f"skills_failures - baseline, {name} tasks"
        directional += (
            _directional(label, gain, _groups(tasks, cards))
            if tasks
            else [
                {
                    "comparison": label,
                    "card": ALL,
                    "tasks": 0,
                    "difference": None,
                    "direction": "no such task",
                }
            ]
        )

    both = []
    for contrast in CONTRASTS:
        solved = dict(solved_by_both(episodes, *ANALYSES[contrast]))
        tasks = set(solved) & set(sets["sets"][contrast]["task_ids"])
        for card, group in _groups(tasks, cards) if tasks else [(ALL, set())]:
            values = [solved[task] for task in sorted(group)]
            both.append(
                {
                    "contrast": contrast,
                    "card": card,
                    "tasks": len(group),
                    "difference": _number(mean(values)) if values else None,
                }
            )

    first = headline["Y-1", DECLARED_SET, 1.0]
    coverage = Fraction(len(covered), len(sets["per_task"]))
    return {
        "prerequisite_gate": gate,
        "verdicts": {
            contrast: {
                "reading": headline[contrast, DECLARED_SET, 1.0],
                "verdict": VERDICTS[contrast][headline[contrast, DECLARED_SET, 1.0]],
                "reading_without_the_split_card_tasks": headline[contrast, WITHOUT_SPLIT, 1.0],
                # When the two differ, the difference is itself a result and is reported;
                # preference does not settle it (A.2's addendum of 1 December, item 5).
                "readings_agree": headline[contrast, DECLARED_SET, 1.0]
                == headline[contrast, WITHOUT_SPLIT, 1.0],
                "readings_at_the_other_ceilings": {
                    str(_number(c)): headline[contrast, DECLARED_SET, _number(c)]
                    for c in CEILINGS[1:]
                },
            }
            for contrast in CONTRASTS
        },
        "escalation": {
            "condition": "the bootstrap interval of Y-1 on its declared set does not exclude zero",
            "fires": first == "contains zero",
            "action_tasks_if_it_fires": list(ESCALATION_TASKS),
        },
        "coverage_gate": {
            "covered": len(covered),
            "tasks": len(sets["per_task"]),
            "rate": _number(coverage),
            "minimum": _number(COVERAGE_MINIMUM),
            "fires": coverage < COVERAGE_MINIMUM,
        },
        "estimates": primary,
        "wilcoxon_uncensored": signed_ranks(episodes, sets, cards),
        "directional": directional,
        "accumulation_episodes_compared_with": compared_with,
        "seen_tasks": sorted(covered & seen_tasks),
        "rates": rates(recorded, covered),
        "solved_by_both": both,
        "slices": by_slice(recorded, gain, cards),
        "excluded": {
            "from Y-1": sorted(set(sets["per_task"]) - covered),
            "from Y-6.2": sorted(set(sets["per_task"]) - matched),
            "from the sensitivity repeat": sorted(SPLIT_CARD_TASKS),
        },
    }


# --- printing -------------------------------------------------------------------------

TABLES = (
    (
        "estimates",
        "Restricted mean difference in model calls (A.3); only the `all` rows are estimates",
    ),
    ("wilcoxon_uncensored", "Wilcoxon signed-rank, tasks with no censored episode (A.3)"),
    ("directional", "Directional, no verdict (A.7)"),
    ("rates", "Rates and the diagnostic ratio, descriptive (A.3, A.5)"),
    ("solved_by_both", "Conditional efficiency, secondary, no verdict (A.3)"),
    ("slices", "Y-1's difference by slice, descriptive (A.7)"),
)


def _cell(value: Any) -> str:
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float):
        return f"{value:.4g}" if abs(value) < 1 else f"{value:.2f}"
    if isinstance(value, dict):
        return ", ".join(f"{k} {v}" for k, v in value.items())
    return str(value)


def _stands(found: str) -> str:
    """The reading as the predicate of "the interval": one of the three is a verb already."""
    return found if found == "contains zero" else f"is {found}"


def render(report: dict[str, Any]) -> str:
    """The report as text, tables in Markdown. The JSON file is the full precision."""
    gate = report["prerequisite_gate"]
    lines = [
        f"prerequisite gate (A.6): {gate['passed']}/{gate['tasks']} = {gate['rate']} against "
        f"{gate['minimum']}, {'passes' if gate['passes'] else 'does not pass'}",
        f"coverage gate (A.7): {report['coverage_gate']['covered']} of "
        f"{report['coverage_gate']['tasks']} tasks, "
        f"{'fires' if report['coverage_gate']['fires'] else 'does not fire'}",
    ]
    for contrast, found in report["verdicts"].items():
        lines += [
            f"{contrast}: the interval {_stands(found['reading'])}; {found['verdict']}",
            f"  without the split-card tasks: {found['reading_without_the_split_card_tasks']}; "
            + ", ".join(
                f"at {c} times the ceiling: {r}"
                for c, r in found["readings_at_the_other_ceilings"].items()
            ),
        ]
    fires = report["escalation"]["fires"]
    lines.append(
        f"escalation trigger (A.7): {'FIRES' if fires else 'does not fire'}"
        + (f", {report['escalation']['action_tasks_if_it_fires']} action tasks" if fires else "")
    )
    for name, title in TABLES:
        rows = report[name]
        columns = list(rows[0])
        lines += ["", title, "", "| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
        lines += ["| " + " | ".join(_cell(row[c]) for c in columns) + " |" for row in rows]
    return "\n".join(lines)
