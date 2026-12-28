"""Step E's second question: does Drive hold every episode the branch was published with.

**What it closes.** The series check before it (`verify_series_merge.py --check`) asks
for the prefixes the merge left, and the experiment's prefixes are not among them. A
Drive file replaced by an older copy that had lost a written slice passed it, as long as
the merge's prefixes were whole. The driver would then count the lost episodes as
unwritten and run a finished slice again (S-91).

**Where the number comes from.** The tip of the results branch, as the remote holds it.
A publish is a session's last act and Drive is never replaced by hand while the
experiment runs (K-215), so at the start of every session the branch's tip names what
Drive must hold at least. The tip is fetched into the checkout's object store and its
record is copied out as a blob into a temporary directory: the branch is not checked
out and the working tree's `results/` is not touched.

**What it reads.** Episodes per experiment prefix, in both files, through the publish
summary's authorizer with one column allowed, `episodes.run_id`. An episode written is
one of the three items the partial-reading rule allows before the full set (K-186).
Nothing else in either record can be read through these connections.

**What it decides.** Per prefix, never on the total: a Drive file behind on one prefix
and ahead on another has lost episodes whatever the totals say.
- Drive behind the branch on any prefix: both counts are printed and the session stops.
- Drive ahead: both counts are printed, with the sentence that a session ended without
  publishing, and the session continues.
- Equal: the session continues.

**It fails closed.** A remote that cannot be asked, a tip that cannot be fetched, and a
blob that cannot be read or opened each stop the session with their own sentence. A
remote without the branch stops it too: that is the state of a fresh repository before
its first publish, and such a session needs a deliberate override, which is not built
(K-216).

Usage, in the Colab checkout (step E of `scripts/colab_bootstrap.sh`):

    uv run python scripts/check_drive_against_branch.py --database <the record on Drive>
"""

from __future__ import annotations

import argparse
import os
import pathlib
import sqlite3
import subprocess
import sys
import tempfile

REPOSITORY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from publish_summary import open_guarded  # noqa: E402

from zihin.declared import (  # noqa: E402
    EXPERIMENT_CONTROL_PREFIX,
    EXPERIMENT_PREFIX,
    RESULT_BRANCH,
)
from zihin.records import ACTIVE_SERIES  # noqa: E402

PREFIXES = (EXPERIMENT_PREFIX, EXPERIMENT_CONTROL_PREFIX)
# The one column this check reads, from either record.
RUN_ID_ONLY = frozenset({("episodes", "run_id")})


class Stop(RuntimeError):
    """The check cannot say that Drive holds what was published; the session does not start."""


def count(path: pathlib.Path) -> dict[str, int]:
    """Episodes per experiment prefix, read through the guard with `run_id` alone."""
    connection = open_guarded(path, RUN_ID_ONLY)
    try:
        counts = dict.fromkeys(PREFIXES, 0)
        for (run_id,) in connection.execute("SELECT run_id FROM episodes"):
            head = run_id.split("-")[0]
            if head in counts:
                counts[head] += 1
    finally:
        connection.close()
    return counts


def _git(checkout: pathlib.Path, *arguments: str, **options) -> subprocess.CompletedProcess:
    # Never a prompt: a credential git cannot find is an answer, not a wait.
    environment = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.run(
        ["git", "-C", str(checkout), *arguments],
        env=environment,
        timeout=600,
        **options,
    )


def _said(done: subprocess.CompletedProcess) -> str:
    text = done.stderr if isinstance(done.stderr, str) else (done.stderr or b"").decode()
    return text.strip() or "(git wrote nothing)"


def published(checkout: pathlib.Path, branch: str, scratch: pathlib.Path) -> tuple[str, dict]:
    """The tip of the branch as the remote holds it, and its counts per prefix."""
    tip_sha = fetch_tip(checkout, branch)
    blob = scratch / "published.sqlite"
    extract(checkout, branch, tip_sha, blob)
    return tip_sha, counted(blob, branch, tip_sha)


def counted(blob: pathlib.Path, branch: str, tip_sha: str) -> dict[str, int]:
    try:
        return count(blob)
    except sqlite3.DatabaseError as error:
        raise Stop(
            f"{ACTIVE_SERIES} at {branch}@{tip_sha[:7]} could not be opened as a record ({error})"
        ) from error


def fetch_tip(checkout: pathlib.Path, branch: str) -> str:
    """Asks the remote for the branch and fetches its tip into the object store. Fails closed."""
    listed = _git(
        checkout,
        "ls-remote",
        "--exit-code",
        "origin",
        f"refs/heads/{branch}",
        capture_output=True,
        text=True,
    )
    if listed.returncode == 2:
        raise Stop(
            f"the remote holds no branch {branch}, so nothing says what Drive must hold. A "
            "repository before its first publish is in this state, and a session there "
            "needs a deliberate override, which does not exist (K-216)."
        )
    if listed.returncode != 0:
        raise Stop(
            f"the remote could not be asked for {branch} (git ls-remote exit "
            f"{listed.returncode}): {_said(listed)}"
        )
    fetched = _git(
        checkout,
        "fetch",
        "--no-tags",
        "--quiet",
        "origin",
        f"refs/heads/{branch}",
        capture_output=True,
        text=True,
    )
    if fetched.returncode != 0:
        raise Stop(
            f"the tip of {branch} could not be fetched (git fetch exit "
            f"{fetched.returncode}): {_said(fetched)}"
        )
    tip = _git(checkout, "rev-parse", "FETCH_HEAD", capture_output=True, text=True)
    if tip.returncode != 0:
        raise Stop(f"the fetched tip of {branch} could not be named: {_said(tip)}")
    return tip.stdout.strip()


def extract(checkout: pathlib.Path, branch: str, tip_sha: str, target: pathlib.Path) -> str:
    """Writes the record at the tip into `target` and returns its blob id. Fails closed."""
    with target.open("wb") as handle:
        shown = _git(
            checkout,
            "cat-file",
            "blob",
            f"{tip_sha}:{ACTIVE_SERIES}",
            stdout=handle,
            stderr=subprocess.PIPE,
        )
    if shown.returncode != 0:
        raise Stop(
            f"{ACTIVE_SERIES} could not be fetched from {branch} at {tip_sha[:7]}: {_said(shown)}"
        )
    named = _git(
        checkout, "rev-parse", f"{tip_sha}:{ACTIVE_SERIES}", capture_output=True, text=True
    )
    return named.stdout.strip()


def compare(drive: dict[str, int], branch: dict[str, int]) -> str:
    """'behind', 'ahead' or 'equal', prefix by prefix."""
    if any(drive[prefix] < branch[prefix] for prefix in PREFIXES):
        return "behind"
    if any(drive[prefix] > branch[prefix] for prefix in PREFIXES):
        return "ahead"
    return "equal"


def line(branch_name: str, tip: str, drive: dict[str, int], branch: dict[str, int]) -> str:
    """What was compared, in one line a person can read in the notebook output."""
    pairs = " | ".join(
        f"{prefix} Drive {drive[prefix]}, published {branch[prefix]}" for prefix in PREFIXES
    )
    return f"Drive record against {branch_name}@{tip[:7]}: {pairs}"


def check(database: pathlib.Path, checkout: pathlib.Path, branch_name: str) -> str:
    if not database.is_file():
        raise Stop(f"{database} does not exist; there is no Drive record to compare")
    try:
        drive = count(database)
    except sqlite3.DatabaseError as error:
        raise Stop(f"{database} could not be opened as a record ({error})") from error
    with tempfile.TemporaryDirectory(prefix="zihin-published-") as scratch:
        tip, branch = published(checkout, branch_name, pathlib.Path(scratch))
    said = line(branch_name, tip, drive, branch)
    verdict = compare(drive, branch)
    if verdict == "behind":
        short = [prefix for prefix in PREFIXES if drive[prefix] < branch[prefix]]
        raise Stop(
            f"{said}. Drive is behind the published branch on {', '.join(short)}: it has "
            "lost episodes that were written and published. The session does not start."
        )
    if verdict == "ahead":
        return f"{said}. Drive is ahead: a session ended without publishing. Continuing."
    return f"{said}. Equal."


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=pathlib.Path, required=True, help="the Drive record")
    parser.add_argument(
        "--checkout", type=pathlib.Path, default=pathlib.Path.cwd(), help="the git checkout"
    )
    # The publish script's name for the branch, declared once (K-221), and its override.
    parser.add_argument("--branch", default=os.environ.get("ZIHIN_RESULT_BRANCH", RESULT_BRANCH))
    options = parser.parse_args()
    try:
        print(check(options.database, options.checkout, options.branch))
    except Stop as stop:
        sys.exit(f"STOPPED: {stop}")


if __name__ == "__main__":
    main()
