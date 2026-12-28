"""What may be read of the experiment before it is finished, and whether its slices pool (K-186).

**Before the full set: descriptive only.** Tasks finished and episodes written.
No pass rate, no model-call count,
nothing by condition, no interval: the preregistration's partial-reading rule
(A.7's addendum of 26 September 2026). `--confirmatory` is refused until every
planned episode is written.

**Whether the slices pool.** Every experiment episode carries its commit in its
manifest. Each commit is compared with the experiment's first one on the
measurement-defining paths (`zihin.records.MEASUREMENT_DEFINING_PATHS`): episodes
whose code differs there from the first episode's in the same way form one
comparability group. A slice that spans two groups, or two consecutive slices in
different groups, cannot be pooled across that change, and the change needs a
dated addendum. A commit git cannot read is a break too - an unreadable
comparison is not an agreement. The script exits non-zero when anything does not
pool, so nothing downstream pools it silently.

**A declared change pools.** A.9's two addenda of 30 November 2026 pool the slices on
both sides of two changes, by content: a path whose pair of blob ids is in
`zihin.declared.ACCEPTED_PATH_CHANGES` is not a difference here (K-219, K-222, K-223).
The driver lets a session start by the same rule, read from the same function. Any
other content on the same path is still a break.

**The confirmatory analysis** (`--confirmatory`) is `zihin.phase_one`, and this is its
only entry (K-241). It refuses, in this order and before it computes a number: a set
that is not complete, slices that do not pool, uncommitted changes in the tree, a
result that already exists (`Y-1` is read once), and a record that is not the ingested
one. The result goes to `results/phase-one-analysis.json` with the commit, the record's
digest and the bootstrap's parameters, and the tables are printed.

Usage:

    uv run python scripts/analyze_experiment.py
    uv run python scripts/analyze_experiment.py --confirmatory
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sqlite3
import subprocess
import sys
from collections.abc import Callable

REPOSITORY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from zihin import phase_one  # noqa: E402
from zihin.colab_environment import for_session  # noqa: E402
from zihin.compiler import call_from_action  # noqa: E402
from zihin.declared import (  # noqa: E402
    ACCEPTED_PATH_CHANGES,
    EXPERIMENT_PREFIX,
    PHASE_ONE_RECORD_SHA256,
    declared_model,
)
from zihin.estimator import load_config  # noqa: E402
from zihin.experiment import descriptive, load_sets  # noqa: E402
from zihin.records import (  # noqa: E402
    ACTIVE_SERIES,
    changed_files,
    path_verdicts,
    uncommitted_paths,
)

RESULT = "results/phase-one-analysis.json"


def undeclared_changes(first: str, commit: str) -> list[str]:
    """The measurement-defining paths that differ, less the declared pairs of contents."""
    return [
        path
        for path, _, _, decision in path_verdicts(
            first, commit, changed_files(first, commit)[1], ACCEPTED_PATH_CHANGES
        )
        if decision is None
    ]


def comparability(
    rows: list[tuple[int, int, str]], defining_between: Callable[[str, str], list[str]]
) -> dict:
    """(episode id, slice, commit) in episode order -> the groups and the breaks."""
    if not rows:
        return {"groups": [], "breaks": [], "poolable": True}
    first = rows[0][2]
    key_of: dict[str, tuple[str, ...]] = {}
    for _, _, commit in rows:
        if commit not in key_of:
            key_of[commit] = (
                () if commit == first else tuple(sorted(defining_between(first, commit)))
            )
    groups: list[tuple[str, ...]] = []
    for _, _, commit in rows:
        if key_of[commit] not in groups:
            groups.append(key_of[commit])
    by_slice: dict[int, list[int]] = {}
    for _, number, commit in rows:
        index = groups.index(key_of[commit])
        if index not in by_slice.setdefault(number, []):
            by_slice[number].append(index)
    breaks = []
    for number, indices in sorted(by_slice.items()):
        if len(indices) > 1:
            breaks.append(f"slice {number} spans comparability groups {sorted(indices)}")
    numbers = sorted(by_slice)
    for a, b in zip(numbers, numbers[1:], strict=False):
        if sorted(by_slice[a]) != sorted(by_slice[b]):
            breaks.append(
                f"slices {a} and {b} ran on code that differs on measurement-defining paths"
            )
    return {
        "groups": [list(key) for key in groups],
        "breaks": breaks,
        "poolable": len(groups) == 1,
    }


def experiment_rows(connection: sqlite3.Connection, prefix: str) -> list[tuple[int, int, str]]:
    return [
        tuple(row)
        for row in connection.execute(
            "SELECT e.episode_id, x.slice, m.code_commit FROM episodes e "
            "JOIN experiment_episodes x ON x.episode_id = e.episode_id "
            "JOIN run_manifests m ON m.run_id = e.run_id "
            "WHERE e.run_id LIKE ? ORDER BY e.episode_id",
            (prefix + "-%",),
        )
    ]


def complete(summary: dict) -> bool:
    """Every planned episode written, on every task of the order."""
    return (
        summary["tasks_finished"] == summary["tasks"]
        and summary["episodes"] >= summary["episodes_planned"]
    )


def report(summary: dict, pooling: dict) -> list[str]:
    """The lines that may be printed before the full set: nothing else."""
    lines = [
        f"tasks finished : {summary['tasks_finished']} of {summary['tasks']}",
        f"episodes       : {summary['episodes']} of {summary['episodes_planned']}",
        f"comparability  : {len(pooling['groups'])} group(s)",
    ]
    for index, key in enumerate(pooling["groups"]):
        changed = ", ".join(key) if key else "the first episode's code"
        lines.append(f"  group {index}: {changed}")
    lines += [f"  BREAK: {line}" for line in pooling["breaks"]]
    return lines


def card_of_session(session: str) -> str | None:
    """The card the session's environment measurement recorded, or None without one."""
    measured = for_session(session, REPOSITORY / "results/colab-ortam")
    return None if measured is None else measured["gpu"]["name"]


def action_element(app: str, api: str, method: str | None) -> str:
    """The skill compiler's symbol for a call: its method and its route template."""
    return call_from_action(app, api, method, "").element


def current_commit() -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()


def confirmatory(connection: sqlite3.Connection, record: pathlib.Path, sets: dict, short: str):
    """The phase-one report on the finished record, with what it was computed from."""
    if (REPOSITORY / RESULT).exists():
        sys.exit(f"REFUSED: {RESULT} exists. Y-1 is read once (docs/11-falsification.tr.md).")
    changed = uncommitted_paths()
    if changed:
        sys.exit(f"REFUSED: the result names the commit it ran on, and {changed} is not in one")
    digest = hashlib.sha256(record.read_bytes()).hexdigest()
    if digest != PHASE_ONE_RECORD_SHA256:
        sys.exit(f"REFUSED: the record's sha256 is {digest}, not the ingested one's (K-238)")
    seed, iterations = load_config()
    gate = phase_one.prerequisite_gate(declared_model(EXPERIMENT_PREFIX), REPOSITORY)
    seen = phase_one.seen_in_accumulation(connection, EXPERIMENT_PREFIX, action_element)
    recorded = phase_one.read(connection, sets, EXPERIMENT_PREFIX, short, card_of_session)
    report = phase_one.analyse(recorded, sets, gate, seen, seed, iterations)
    inputs = {
        "record": ACTIVE_SERIES,
        "record_sha256": digest,
        "episodes": len(recorded),
        "analysis_commit": current_commit(),
        "bootstrap_seed": seed,
        "bootstrap_iterations": iterations,
    }
    return {"what": "phase 1's preregistered analysis (K-241)", "inputs": inputs, **report}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--confirmatory", action="store_true", help="refused until the full set is written"
    )
    options = parser.parse_args()
    short = declared_model(EXPERIMENT_PREFIX).split(":")[1].split("-")[0]
    sets = load_sets()
    path = REPOSITORY / ACTIVE_SERIES
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        summary = descriptive(connection, sets, EXPERIMENT_PREFIX, short)
        pooling = comparability(experiment_rows(connection, EXPERIMENT_PREFIX), undeclared_changes)
        for line in report(summary, pooling):
            print(line)
        if options.confirmatory and not complete(summary):
            sys.exit(
                "REFUSED: the full set is not written. Before it, the experiment is read "
                "descriptively only (preregistration A.7, K-186)."
            )
        if not pooling["poolable"]:
            sys.exit("the slices do not pool across a measurement-defining change; see the breaks")
        if not options.confirmatory:
            return
        try:
            result = confirmatory(connection, path, sets, short)
        except phase_one.NotAnalysable as refusal:
            sys.exit("REFUSED, and no number was computed:\n" + "\n".join(refusal.problems))
    finally:
        connection.close()
    text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with (REPOSITORY / RESULT).open("x", encoding="utf-8") as file:
        file.write(text)
    print()
    print(phase_one.render(result))
    print()
    print(f"written: {RESULT}")


if __name__ == "__main__":
    main()
