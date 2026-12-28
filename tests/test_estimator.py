"""The declared estimator, against data whose answer is known (A.3, K-240).

Every number below can be worked out by hand, so a failing test means the estimator
changed and not that the data moved.
"""

from __future__ import annotations

import ast
import itertools
import random
from fractions import Fraction
from pathlib import Path

import pytest

from zihin import estimator
from zihin.estimator import (
    BASELINE,
    CEILINGS,
    Episode,
    EstimatorError,
    bootstrap_ci,
    paired,
    restricted,
    signed_rank,
    solved_by_both,
    uncensored,
)

REPOSITORY = Path(__file__).resolve().parents[1]
ARM = "skills_failures"


def _cell(task: str, condition: str, *calls: int, failed: tuple[int, ...] = (), ceiling: int = 20):
    """One episode for each count; the seeds in `failed` did not pass."""
    return [Episode(task, condition, s, c, ceiling, s not in failed) for s, c in enumerate(calls)]


# --- restriction and censoring ------------------------------------------------------


def test_a_censored_episode_enters_at_the_ceiling_and_not_at_its_own_count() -> None:
    assert restricted(Episode("t", ARM, 0, 7, 20, False)) == 20
    assert restricted(Episode("t", ARM, 0, 7, 20, True)) == 7


@pytest.mark.parametrize(("multiplier", "ceiling"), [(1, 20), (1.5, 30), (2, 40)])
def test_the_multiplier_moves_the_censored_episode_only(multiplier, ceiling) -> None:
    assert restricted(Episode("t", ARM, 0, 7, 20, False), multiplier) == ceiling
    assert restricted(Episode("t", ARM, 0, 7, 20, True), multiplier) == 7


def test_a_count_past_the_ceiling_is_restricted_to_it() -> None:
    assert restricted(Episode("t", ARM, 0, 25, 20, True)) == 20
    assert restricted(Episode("t", ARM, 0, 25, 20, True), Fraction(3, 2)) == 25


def test_the_declared_ceilings_are_one_and_the_two_repeats() -> None:
    assert [float(c) for c in CEILINGS] == [1.0, 1.5, 2.0]


# --- the seeds ------------------------------------------------------------------------


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_every_seed_moves_the_difference_by_its_third(seed) -> None:
    """The removed script kept the last seed: two of these three cases gave no change."""
    counts = [10, 10, 10]
    before = dict(
        paired([*_cell("t", BASELINE, 9, 9, 9), *_cell("t", ARM, *counts)], ARM, BASELINE)
    )
    counts[seed] += 3
    after = dict(paired([*_cell("t", BASELINE, 9, 9, 9), *_cell("t", ARM, *counts)], ARM, BASELINE))
    assert before == {"t": 1} and after == {"t": 2}


def test_restriction_comes_before_the_mean() -> None:
    """(4 + 20 + 6) / 3 = 10. The mean first and the ceiling after would give 20."""
    episodes = [*_cell("t", ARM, 4, 1, 6, failed=(1,)), *_cell("t", BASELINE, 10, 10, 10)]
    assert paired(episodes, ARM, BASELINE) == [("t", 0)]


def test_a_repeated_cell_raises_instead_of_dropping_one() -> None:
    twice = [Episode("t", ARM, 0, 5, 20, True), Episode("t", ARM, 0, 9, 20, True)]
    with pytest.raises(EstimatorError, match="twice"):
        paired([*twice, *_cell("t", BASELINE, 9)], ARM, BASELINE)


def test_arms_with_different_seeds_raise() -> None:
    with pytest.raises(EstimatorError, match="same seeds"):
        paired([*_cell("t", ARM, 5, 5), *_cell("t", BASELINE, 9, 9, 9)], ARM, BASELINE)


# --- the two subsets -------------------------------------------------------------------


def test_one_censored_episode_in_either_arm_takes_the_task_out_of_the_subset() -> None:
    episodes = [
        *_cell("a", ARM, 5, 6, 7),
        *_cell("a", BASELINE, 9, 9, 9),
        *_cell("b", ARM, 5, 6, 7, failed=(2,)),
        *_cell("b", BASELINE, 9, 9, 9),
        *_cell("c", ARM, 5, 6, 7),
        *_cell("c", BASELINE, 9, 9, 9, failed=(0,)),
    ]
    assert uncensored(episodes, ARM, BASELINE) == [("a", -3)]


def test_conditional_efficiency_averages_the_passing_seeds() -> None:
    episodes = [
        *_cell("a", ARM, 4, 1, 6, failed=(1,)),
        *_cell("a", BASELINE, 9, 9, 9),
        *_cell("b", ARM, 5, 5, 5, failed=(0, 1, 2)),
        *_cell("b", BASELINE, 9, 9, 9),
    ]
    assert solved_by_both(episodes, ARM, BASELINE) == [("a", -4)]


# --- the bootstrap ----------------------------------------------------------------------


def test_the_bootstrap_is_reproducible_and_reaches_the_seed() -> None:
    values = [float(v) for v in range(1, 21)]
    first = bootstrap_ci(values, seed=7, iterations=400)
    assert first == bootstrap_ci(values, seed=7, iterations=400)
    assert first != bootstrap_ci(values, seed=8, iterations=400)
    assert first[0] < 10.5 < first[1]


def test_the_bootstrap_takes_the_two_and_a_half_per_cent_points() -> None:
    """Against the normal limit: a mean of 400 values has a standard error of sd / 20."""
    generator = random.Random(3)
    values = [generator.gauss(0, 1) for _ in range(400)]
    low, high = bootstrap_ci(values, seed=1, iterations=4000)
    middle = sum(values) / 400
    error = (sum((v - middle) ** 2 for v in values) / 400) ** 0.5 / 20
    assert (middle - low) / error == pytest.approx(1.96, abs=0.12)
    assert (high - middle) / error == pytest.approx(1.96, abs=0.12)


def test_an_interval_of_nothing_raises() -> None:
    with pytest.raises(EstimatorError):
        bootstrap_ci([], seed=1, iterations=10)


# --- the signed-rank test -----------------------------------------------------------------


def _by_enumeration(values: list[int]) -> float:
    """The two-sided p over every sign assignment, by its definition."""
    sizes = sorted(abs(v) for v in values)
    rank = {
        s: Fraction(sum(i + 1 for i, x in enumerate(sizes) if x == s), sizes.count(s))
        for s in sizes
    }
    ranks = [rank[abs(v)] for v in values]
    observed = sum(r for r, v in zip(ranks, values, strict=True) if v > 0)
    sums = [
        sum(r for r, up in zip(ranks, signs, strict=True) if up)
        for signs in itertools.product((False, True), repeat=len(values))
    ]
    below = sum(s <= observed for s in sums)
    above = sum(s >= observed for s in sums)
    return min(1.0, 2 * min(below, above) / len(sums))


@pytest.mark.parametrize(
    "values",
    [
        [-3, -4, -2, -5, -1, -6, -7],
        [1, -2, 3, -4, 5],
        [2, 2, -2, 5, -1, 1, 1],
        [1],
        [-1, 1],
        [3, 3, 3, 3, -1, -1, 2, -2, 6],
    ],
)
def test_the_signed_rank_p_is_the_enumerated_one(values) -> None:
    assert signed_rank([Fraction(v) for v in values]).p == pytest.approx(_by_enumeration(values))


def test_seven_differences_of_one_sign_give_one_in_sixty_four() -> None:
    test = signed_rank([Fraction(-v) for v in range(1, 8)])
    assert (test.positive, test.negative, test.p) == (0.0, 28.0, 2 / 128)


def test_zeros_are_dropped_and_counted() -> None:
    with_zeros = signed_rank([Fraction(v) for v in (0, 0, 1, 2, -3)])
    assert with_zeros.zeros == 2 and with_zeros.tasks == 5
    assert with_zeros.p == signed_rank([Fraction(v) for v in (1, 2, -3)]).p


def test_no_difference_left_is_not_computed() -> None:
    assert signed_rank([Fraction(0), Fraction(0)]).p is None
    assert signed_rank([]).p is None


def test_equal_thirds_are_ties() -> None:
    """1/3 reached two ways differs in the last bit as a float, and would not tie."""
    a = Fraction(1, 3)
    b = Fraction(7, 3) - Fraction(2)
    assert float(7 / 3 - 2) != 1 / 3
    assert signed_rank([a, -b]).positive == signed_rank([a, -b]).negative == 1.5


# --- the configuration -----------------------------------------------------------------------


@pytest.mark.parametrize("missing", ["bootstrap_seed", "bootstrap_iterations"])
def test_the_config_has_no_silent_default(missing, tmp_path, monkeypatch) -> None:
    lines = [row for row in ("bootstrap_seed: 1", "bootstrap_iterations: 10") if missing not in row]
    config = tmp_path / "analysis.yaml"
    config.write_text("\n".join(lines), encoding="utf-8")
    monkeypatch.setattr(estimator, "CONFIG", config)
    with pytest.raises(SystemExit, match=missing):
        estimator.load_config()


# --- one code path ----------------------------------------------------------------------------


def _imports(path: Path) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module:
            found |= {node.module, *(f"{node.module}.{alias.name}" for alias in node.names)}
        elif isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
    return found


def _sources() -> list[Path]:
    return [*REPOSITORY.glob("src/zihin/*.py"), *REPOSITORY.glob("scripts/**/*.py")]


def test_only_one_path_leads_from_the_record_to_a_confirmatory_number() -> None:
    """The report has one caller, and the estimator's other users read no experiment row."""
    readers = {p.name for p in _sources() if "zihin.phase_one" in _imports(p)}
    assert readers == {"analyze_experiment.py"}
    users = {p.name for p in _sources() if "zihin.estimator" in _imports(p)}
    simulations = {
        "derive_pass_threshold.py",
        "measure_sample_size.py",
        "measure_interval_width.py",
    }
    assert users == {"phase_one.py", "analyze_experiment.py", *simulations}
    for path in _sources():
        if path.name in simulations:
            assert "sqlite3" not in _imports(path), path.name
            assert "zihin.records.pre_experiment_passing_costs" in _imports(path), path.name


def test_the_bootstrap_is_written_once() -> None:
    """A second copy would be a second analysis, whatever it is called from."""
    owners = {
        path.name
        for path in _sources()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.FunctionDef)
        and node.name in ("bootstrap_ci", "signed_rank", "restricted", "paired")
    }
    assert owners == {"estimator.py"}
    assert not (REPOSITORY / "scripts/analyze_pilot.py").exists()
