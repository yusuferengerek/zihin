"""Step E: the session's record is the record at the tip of the results branch (K-224).

**Where the record lives.** On the results branch. Every finished task publishes the whole
record there and the session ends with a publish, so the tip holds every episode any
session finished. A session starts from it: the record at the tip is written onto the
runtime's disk, and the runtime's copy is verified to be that blob, by its git blob id.

**What it replaces.** K-216 compared a Drive record with the tip, prefix by prefix, and
stopped when Drive was behind. Here the session's record is the tip's blob itself, so it
holds everything the branch was published with by identity, not by a count. That is at
least as strong, and it does not depend on Drive at all.

**Drive, when it is mounted and holds a record.** The branch wins. The Drive copy is no
longer read into the run or written by it. It is counted and compared with the tip, prefix
by prefix, and the comparison is printed:
- behind or equal: it is a stale copy, and the session continues from the branch;
- ahead on any prefix: Drive holds experiment episodes the branch does not. Starting from
  the branch would run them again and leave the Drive copy behind, so the session stops
  and names the counts. Publish that copy or set it aside first.

**Fails closed** with the failures of K-216: a remote that cannot be asked, a branch that
does not exist, a tip that cannot be fetched, a blob that cannot be read or opened.

Usage, in the Colab checkout:

    uv run python scripts/record_from_branch.py --output results/zihin-3.sqlite [--drive <file>]
"""

from __future__ import annotations

import argparse
import os
import pathlib
import sqlite3
import sys
import time

REPOSITORY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from check_drive_against_branch import (  # noqa: E402
    PREFIXES,
    Stop,
    _git,
    count,
    counted,
    extract,
    fetch_tip,
)

from zihin.declared import RESULT_BRANCH  # noqa: E402


def restore(checkout: pathlib.Path, branch: str, output: pathlib.Path) -> tuple[str, str, dict]:
    """Writes the tip's record to `output`, verifies it by blob id, and counts it."""
    started = time.monotonic()
    tip = fetch_tip(checkout, branch)
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = output.with_name(output.name + ".from-branch")
    blob = extract(checkout, branch, tip, staging)
    written = _git(
        checkout, "hash-object", "--no-filters", str(staging), capture_output=True, text=True
    ).stdout.strip()
    if not blob or written != blob:
        staging.unlink(missing_ok=True)
        raise Stop(
            f"the record written from {branch}@{tip[:7]} is not its blob "
            f"({written or 'unhashed'} against {blob or 'unnamed'})"
        )
    counts = counted(staging, branch, tip)
    # A link left by a session that kept the record on Drive is replaced, not followed.
    if output.is_symlink():
        output.unlink()
    os.replace(staging, output)
    seconds = time.monotonic() - started
    pairs = ", ".join(f"{prefix} {counts[prefix]}" for prefix in PREFIXES)
    print(
        f"record: {branch}@{tip[:7]}, blob {blob[:12]}, {output.stat().st_size} bytes, "
        f"{pairs}, in {seconds:.1f} s -> {output}"
    )
    return tip, blob, counts


def judge_drive(drive: pathlib.Path, branch: str, tip: str, published: dict[str, int]) -> str:
    """The line about the Drive copy, or a Stop when it holds what the branch does not."""
    try:
        held = count(drive)
    except sqlite3.DatabaseError as error:
        raise Stop(f"the Drive copy {drive} could not be opened as a record ({error})") from error
    pairs = " | ".join(
        f"{prefix} Drive {held[prefix]}, published {published[prefix]}" for prefix in PREFIXES
    )
    ahead = [prefix for prefix in PREFIXES if held[prefix] > published[prefix]]
    if ahead:
        raise Stop(
            f"Drive copy against {branch}@{tip[:7]}: {pairs}. Drive is ahead on "
            f"{', '.join(ahead)}: it holds experiment episodes the branch does not. The session "
            "starts from the branch and would run them again; publish that copy or set it aside "
            "first."
        )
    return f"Drive copy against {branch}@{tip[:7]}: {pairs}. Not used; the branch is the record."


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    parser.add_argument("--drive", type=pathlib.Path, default=None, help="a Drive record, if any")
    parser.add_argument("--checkout", type=pathlib.Path, default=pathlib.Path.cwd())
    parser.add_argument("--branch", default=os.environ.get("ZIHIN_RESULT_BRANCH", RESULT_BRANCH))
    options = parser.parse_args()
    try:
        tip, _, counts = restore(options.checkout, options.branch, options.output)
        if options.drive is not None and options.drive.is_file():
            print(judge_drive(options.drive, options.branch, tip, counts))
    except Stop as stop:
        sys.exit(f"STOPPED: {stop}")


if __name__ == "__main__":
    main()
