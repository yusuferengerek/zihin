"""The two lines a publish may say about the experiment, read under a guard (K-213).

**What it prints.** Tasks finished and episodes written: the two items the partial-reading
rule allows before the full set (preregistration A.7, K-186, K-229). They come from
`zihin.experiment.descriptive`, the function behind the driver's closing summary and
`scripts/analyze_experiment.py`, in the words of the analysis report. A test pins the
words to that report.

**Why the record is opened under a guard.** The publish script used to count passed
episodes and termination reasons itself, and it wrote both into the commit message of
the first slice (S-90). A test on a report catches a line in the report. It does not
stop a query. Here the record is opened with an SQLite authorizer that allows the four
columns the two printed items need and denies every other column read, so a summary that
reaches for an outcome stops with an error instead of printing it.

**The four columns.** `episodes.run_id`, `episodes.episode_id`,
`episodes.duration_seconds` and `verifier_results.episode_id`. The last one says that an
episode was scored, which is how `descriptive` counts it as written. No verdict, no
termination reason, no model-call count and no token count can be read through this
connection.

**Only the experiment.** The two items are counted against the experiment's declared
order, so another prefix has no order to count tasks against and is refused.

Usage, in the checkout that holds the record:

    uv run python scripts/publish_summary.py dny
"""

from __future__ import annotations

import argparse
import pathlib
import sqlite3
import sys

REPOSITORY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from zihin.declared import EXPERIMENT_PREFIX, declared_model  # noqa: E402
from zihin.experiment import descriptive, load_sets  # noqa: E402
from zihin.records import ACTIVE_SERIES  # noqa: E402

READABLE = frozenset(
    {
        ("episodes", "run_id"),
        ("episodes", "episode_id"),
        ("episodes", "duration_seconds"),
        ("verifier_results", "episode_id"),
    }
)


class SummaryError(RuntimeError):
    """The record is absent, holds nothing of the run, or the prefix is not the experiment's."""


def guard_for(readable: frozenset[tuple[str, str]]):
    """An SQLite authorizer for one allow-list: a column read outside it is denied.

    SQLite reports a table that a statement reads for no column value, as in `COUNT(*)`,
    with an empty column name. That reads no value and is allowed. The bootstrap's Drive
    check opens both records through this with `episodes.run_id` alone (K-216).
    """

    def guard(
        action: int,
        table: str | None,
        column: str | None,
        _database: str | None,
        _source: str | None,
    ) -> int:
        if action == sqlite3.SQLITE_READ and column and (table, column) not in readable:
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    return guard


# The publish summary's authorizer: the four columns in `READABLE`.
guard = guard_for(READABLE)


def open_guarded(
    path: pathlib.Path, readable: frozenset[tuple[str, str]] = READABLE
) -> sqlite3.Connection:
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    connection.set_authorizer(guard_for(readable))
    return connection


def lines(summary: dict) -> list[str]:
    """The two permitted items, in the words of the analysis report."""
    return [
        f"tasks finished : {summary['tasks_finished']} of {summary['tasks']}",
        f"episodes       : {summary['episodes']} of {summary['episodes_planned']}",
    ]


def summarise(path: pathlib.Path, prefix: str, sets: dict, short: str) -> list[str]:
    if prefix != EXPERIMENT_PREFIX:
        raise SummaryError(
            f"the publish summary counts the experiment ({EXPERIMENT_PREFIX!r}) against its "
            f"declared order; {prefix!r} has no declared order to count tasks against (K-213)"
        )
    if not path.exists():
        raise SummaryError(
            f"{path} does not exist. NO RESULT WAS PRODUCED: the run did not start, or it "
            "wrote somewhere else. This is not 'nothing to publish' - there is nothing to "
            "publish because there is nothing."
        )
    connection = open_guarded(path)
    try:
        summary = descriptive(connection, sets, prefix, short)
        if not summary["episodes"]:
            total = connection.execute("SELECT COUNT(*) FROM episodes").fetchone()[0]
            raise SummaryError(
                f"the database holds {total} episode(s) but none scored with the prefix "
                f"{prefix!r}. NO RESULT WAS PRODUCED FOR THIS RUN. An empty set is not a "
                "successful run with nothing to say."
            )
    finally:
        connection.close()
    return lines(summary)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix")
    parser.add_argument(
        "--database",
        type=pathlib.Path,
        default=pathlib.Path(ACTIVE_SERIES),
        help="the record, relative to the working directory",
    )
    options = parser.parse_args()
    short = declared_model(EXPERIMENT_PREFIX).split(":")[1].split("-")[0]
    try:
        report = summarise(options.database, options.prefix, load_sets(), short)
    except SummaryError as error:
        sys.exit(str(error))
    except sqlite3.DatabaseError as error:
        sys.exit(
            f"the record could not be read under the publish guard ({error}). The summary "
            "may read only the columns in READABLE; an outcome column is never one of them."
        )
    for line in report:
        print(line)


if __name__ == "__main__":
    main()
