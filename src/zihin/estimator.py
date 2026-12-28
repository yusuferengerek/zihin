"""The estimator the preregistration binds, in one place (A.3, K-240, K-241).

**One estimator.** The phase-one analysis (`zihin.phase_one`) and the three setup
measurements that simulate it import these functions. The pilot script that used to
hold them kept one episode per task and condition, so with three seeds it analysed
the last one and dropped the other two in silence. It was removed. Here a second
episode of the same cell with the same seed raises, and so does a task whose two
arms do not carry the same seeds.

**The order of operations is the declaration of 28 December 2026** (A.3's addendum):
each episode is restricted at its ceiling, the seeds of a task and condition are
averaged, the difference is taken per task, and the bootstrap resamples tasks.

**Censoring is the verifier's verdict, never the termination reason** (K-53). A
censored episode enters at the ceiling and not at its own count (K-40): an episode
that gave up after three calls would otherwise look efficient.

**Exact arithmetic up to the bootstrap.** Counts and ceilings are integers and the
means are over three seeds, so every task difference is a fraction. As floating
point numbers two equal differences can come out unequal in the last bit, and the
signed-rank test would then see no tie where there is one. Values stay `Fraction`
until the bootstrap, which needs their size and not their identity.

**No new dependency.** The bootstrap and the signed-rank test are written here
rather than pulled in, because adding a numerical package to this project is a
decision, not a convenience.
"""

from __future__ import annotations

import pathlib
import random
import statistics
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from fractions import Fraction

REPOSITORY = pathlib.Path(__file__).resolve().parents[2]
CONFIG = REPOSITORY / "config/analysis.yaml"

BASELINE = "baseline"
IRRELEVANT = "irrelevant_retrieval"
# A.3: the ceiling itself, then the sensitivity analysis at 1.5 and 2 times it.
CEILINGS = (Fraction(1), Fraction(3, 2), Fraction(2))


class EstimatorError(ValueError):
    """Episodes the declared estimator is not defined on."""


@dataclass(frozen=True)
class Episode:
    """One episode as the estimator needs it, independent of where it was read from."""

    task: str
    condition: str
    seed: int
    model_calls: int
    step_ceiling: int
    passed: bool

    @property
    def censored(self) -> bool:
        return not self.passed


def restricted(episode: Episode, multiplier: Fraction | int = 1) -> Fraction:
    """The episode's model calls restricted at `multiplier` times its ceiling.

    A censored episode contributes the restricted ceiling itself: it is known to
    have needed at least that many calls, and nothing is known beyond it.
    """
    ceiling = episode.step_ceiling * Fraction(multiplier)
    return ceiling if episode.censored else min(Fraction(episode.model_calls), ceiling)


def by_cell(episodes: Iterable[Episode], condition: str) -> dict[str, dict[int, Episode]]:
    """task -> seed -> episode, for one condition. A repeated cell raises."""
    cells: dict[str, dict[int, Episode]] = {}
    for episode in episodes:
        if episode.condition != condition:
            continue
        seeds = cells.setdefault(episode.task, {})
        if episode.seed in seeds:
            raise EstimatorError(
                f"{episode.task}, {condition}, seed {episode.seed} is there twice; "
                "one of the two would be dropped in silence"
            )
        seeds[episode.seed] = episode
    return cells


def _shared(
    episodes: Sequence[Episode], treatment: str, control: str
) -> list[tuple[str, list[Episode], list[Episode]]]:
    """The tasks both arms hold, each with the same seeds in both."""
    left, right = by_cell(episodes, treatment), by_cell(episodes, control)
    pairs = []
    for task in sorted(set(left) & set(right)):
        if set(left[task]) != set(right[task]):
            raise EstimatorError(
                f"{task}: {treatment} holds seeds {sorted(left[task])} and {control} "
                f"holds {sorted(right[task])}; the arms are averaged over the same seeds"
            )
        pairs.append((task, list(left[task].values()), list(right[task].values())))
    return pairs


def mean(values: Sequence[Fraction]) -> Fraction:
    return sum(values, Fraction(0)) / len(values)


def arm_means(
    episodes: Sequence[Episode], condition: str, multiplier: Fraction | int = 1
) -> dict[str, Fraction]:
    """Each task's restricted calls under one condition, averaged over its seeds."""
    return {
        task: mean([restricted(e, multiplier) for e in seeds.values()])
        for task, seeds in by_cell(episodes, condition).items()
    }


def paired(
    episodes: Sequence[Episode], treatment: str, control: str, multiplier: Fraction | int = 1
) -> list[tuple[str, Fraction]]:
    """(task, treatment - control), restricted at the ceiling and averaged over seeds."""
    return [
        (
            task,
            mean([restricted(e, multiplier) for e in left])
            - mean([restricted(e, multiplier) for e in right]),
        )
        for task, left, right in _shared(episodes, treatment, control)
    ]


def uncensored(
    episodes: Sequence[Episode], treatment: str, control: str
) -> list[tuple[str, Fraction]]:
    """The paired differences of the tasks with no censored episode in either arm.

    Every seed of both conditions has to have passed. On these tasks the difference is
    the primary analysis's own number, with nothing in it set by a ceiling, so the
    ceiling's multiplier does not reach it.
    """
    open_tasks = {
        task
        for task, left, right in _shared(episodes, treatment, control)
        if not any(e.censored for e in (*left, *right))
    }
    return [pair for pair in paired(episodes, treatment, control) if pair[0] in open_tasks]


def solved_by_both(
    episodes: Sequence[Episode], treatment: str, control: str
) -> list[tuple[str, Fraction]]:
    """Conditional efficiency, A.3's secondary analysis: over passing seeds only.

    A task enters when each condition passed it at least once, and each arm's mean is
    over the seeds that passed. Selection on the outcome is built into it, which is why
    A.3 calls it secondary and it gives no verdict.
    """
    pairs = []
    for task, left, right in _shared(episodes, treatment, control):
        passed = [[restricted(e) for e in arm if e.passed] for arm in (left, right)]
        if all(passed):
            pairs.append((task, mean(passed[0]) - mean(passed[1])))
    return pairs


def bootstrap_ci(
    values: Sequence[Fraction | float], seed: int, iterations: int, alpha: float = 0.05
) -> tuple[float, float]:
    """Percentile interval by resampling the task set, with a declared seed.

    Resampling is over tasks, not episodes, because the pairing is by task: resampling
    episodes would break the pairing and count the seeds of one task as independent
    observations.
    """
    if not values:
        raise EstimatorError("no task to resample; an interval of nothing is not a number")
    numbers = [float(value) for value in values]
    generator = random.Random(seed)
    means = []
    for _ in range(iterations):
        sample = [numbers[generator.randrange(len(numbers))] for _ in numbers]
        means.append(statistics.fmean(sample))
    means.sort()
    low = means[max(0, int(alpha / 2 * iterations) - 1)]
    high = means[min(iterations - 1, int((1 - alpha / 2) * iterations))]
    return (low, high)


@dataclass(frozen=True)
class SignedRank:
    """Wilcoxon's signed-rank test on one set of paired differences."""

    tasks: int
    zeros: int
    positive: float
    negative: float
    # None when no difference is left to rank: the test is not computed, not passed.
    p: float | None


def signed_rank(values: Sequence[Fraction]) -> SignedRank:
    """The two-sided test, with the exact null distribution.

    Zero differences are dropped, as Wilcoxon's own procedure does, and counted. Equal
    sizes share their average rank. The p value is exact and conditional on the ties:
    under the null each rank carries either sign with probability one half, and the
    distribution of the positive sum is counted rather than approximated. The version
    this replaces used the normal approximation without the tie correction its text
    claimed, and refused under six pairs. The uncensored subset is small and its
    differences are thirds of small integers, so both would have mattered.
    """
    nonzero = [Fraction(value) for value in values if value != 0]
    zeros = len(values) - len(nonzero)
    if not nonzero:
        return SignedRank(len(values), zeros, 0.0, 0.0, None)
    order = sorted(nonzero, key=abs)
    # Twice the average rank is an integer, so the sums are counted without rounding.
    doubled: list[tuple[int, bool]] = []
    index = 0
    while index < len(order):
        stop = index
        while stop + 1 < len(order) and abs(order[stop + 1]) == abs(order[index]):
            stop += 1
        doubled += [(index + stop + 2, value > 0) for value in order[index : stop + 1]]
        index = stop + 1
    total = sum(rank for rank, _ in doubled)
    positive = sum(rank for rank, is_positive in doubled if is_positive)
    ways = [1] + [0] * total
    for rank, _ in doubled:
        for reached in range(total, rank - 1, -1):
            ways[reached] += ways[reached - rank]
    tail = min(sum(ways[: positive + 1]), sum(ways[positive:]))
    p = min(Fraction(1), Fraction(2 * tail, 2 ** len(doubled)))
    return SignedRank(len(values), zeros, positive / 2, (total - positive) / 2, float(p))


def load_config() -> tuple[int, int]:
    """The bootstrap's seed and iteration count, with no silent default (S-30's rule)."""
    if not CONFIG.exists():
        raise SystemExit(f"{CONFIG.name} does not exist. The seed has no default.")
    settings: dict[str, int] = {}
    for line in CONFIG.read_text(encoding="utf-8").splitlines():
        if ":" in line and not line.lstrip().startswith("#"):
            name, _, value = line.partition(":")
            try:
                settings[name.strip()] = int(value.split("#")[0].strip())
            except ValueError:
                continue
    for required in ("bootstrap_seed", "bootstrap_iterations"):
        if required not in settings:
            raise SystemExit(f"{CONFIG.name}: {required} is not set and has no default.")
    return settings["bootstrap_seed"], settings["bootstrap_iterations"]
