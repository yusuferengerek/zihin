"""Does every dated addendum carry a date the git record can confirm?

**Why it exists.** A preregistration is worth what its dates are worth. "Declared
before the run" is a claim about time, and the only thing that can settle it is
the record: the commit that carried the declaration into the repository. A date
typed into a document is a claim; a commit date is evidence. When the two
disagree, the document is quietly stronger than the record supports — which is
exactly what happened once here, where an addendum dated itself four days before
the commit that wrote it, turning a four-hour lead over the run into a four-day
one.

**What it checks.** Only lines that date *themselves* — an addendum, a
correction, a closure: "Ek — 25 Ağustos 2026", "Kapandı, 18 Ağustos 2026",
"Date correction, 2026-08-26". Those say when the writing happened, so the
record can check them.

**The markers come in pairs, and that is the rule.** Each kind of self-dating line
has a Turkish word and an English word (`MARKERS`): Ek and Addendum, Düzeltme and
Correction, Tarih düzeltmesi and Date correction, Kapandı and Closed, and so on. A
translation may use the English word of the pair its source used; a new kind of
line enters as a pair or not at all.

**What it does not check.** Lines that record when an *event* happened ("the
gate fired on 11 August"). Those are written down later by design, and the date
belongs to the event, not to the sentence.

**Translations are checked differently.** An `.en.md` file is written after its
`.tr.md` source and carries the source's dates, so its own commit date proves
nothing. What matters there is that the translation did not *change* a date, so
the two halves of a bilingual pair are compared as multisets of dates instead —
the parity check's idea, applied to dates rather than to backticked spans.

**The escape hatch, and why it is narrow.** A corrected date can never match its
own commit: correcting the text creates a new commit today. So a mismatch is
also accepted when the surrounding paragraph carries a correction note naming a
commit **whose date is the written date**. Naming the commit is the whole point;
a note without one silences nothing.

**A declared style edit is looked through, and nothing else is.** On 28 December 2026
the wording of the documents was edited (`STYLE_EDITS`). A line that edit reworded was
first added by the edit, so its own commit says nothing about when the text was written.
For such a line the check takes the line at the same position among the dated lines of
the same file just before the edit, and asks for the commit that wrote that one. This is
accepted only if the edit left the file's dated lines as they were: the same markers with
the same dates in the same order. If it added, dropped, moved or changed one, every line
it touched in that file is reported.

**Where it runs.** In `local_checks.sh`, not in CI. It reads the whole history
with `git log --all -S`, and CI checks out one commit deep; asking a shallow
clone when a text was written gets no answer, and a check that cannot see its
subject must decline rather than pass.

**What the history queries leave out.** The record databases. `-S` reads both sides of
every file a commit changed, and the results branch gains a whole record with each finished
task (K-224): 58 of them were 2.1 GB on 25 December 2026, against 72 MB for every Markdown
file ever committed, and each of the 133 queries read them all. A record is written by a
run, so no line of a document was ever written in one (K-235).

Usage:

    uv run python scripts/check_dates.py
"""

from __future__ import annotations

import collections
import concurrent.futures
import datetime
import functools
import os
import pathlib
import re
import subprocess
import sys

REPOSITORY = pathlib.Path(__file__).resolve().parents[1]
# A shape change that stopped these patterns from matching would leave the check
# reporting "every date holds" over nothing at all.
FLOOR = 15

MONTHS = {
    "Ocak": 1,
    "Şubat": 2,
    "Mart": 3,
    "Nisan": 4,
    "Mayıs": 5,
    "Haziran": 6,
    "Temmuz": 7,
    "Ağustos": 8,
    "Eylül": 9,
    "Ekim": 10,
    "Kasım": 11,
    "Aralık": 12,
}
ENGLISH = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12,
}
NAMED = dict(MONTHS, **ENGLISH)
NAMES = "|".join(NAMED)
TURKISH = re.compile(rf"\b(\d{{1,2}}) ({NAMES}) (\d{{4}})\b")
ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
# The markers of a line that dates itself, as pairs: the Turkish source's word and
# the English translation's word for the same kind of line. The pattern is built
# from the pairs, so a marker cannot enter in one language only. It did once:
# "Düzeltme" had no English counterpart, and the correct translation,
# "Correction", was invisible to the pair comparison below, which then reported
# the source's date as missing from the translation.
MARKERS = (
    ("Ek", "Addendum"),
    ("Düzeltme", "Correction"),
    ("Tarih düzeltmesi", "Date correction"),
    ("Kapandı", "Closed"),
    ("Gerçekleşti", "(?:It )?[Hh]appened"),
    ("Üçüncü örnek", "A third instance"),
    ("Sınanmamış izin", "An untested permission"),
)
SELF_DATING = re.compile(
    r"^#{0,4}\s*[*_]*\s*(?:" + "|".join(rf"{word}\b" for pair in MARKERS for word in pair) + ")"
)
COMMIT = re.compile(r"`([0-9a-f]{7,40})`")
CORRECTION = re.compile(r"Tarih düzeltmesi|Date correction")
LOOKAHEAD = 8
RECORDS_LEFT_OUT = ":(exclude)*.sqlite"
# Commits that edited the documents' wording and declared that no fact changed. A commit
# is added here only by a decision in the ledger.
STYLE_EDITS: tuple[str, ...] = (
    "e8870499e93b45ea890e0f9c757aa2fa3da8977f",  # K-244
)
# Each query is its own git process and waits on nothing but the disk and one core.
WORKERS = min(8, os.cpu_count() or 1)


def parse(line: str) -> datetime.date | None:
    """The first date on a line, in either notation."""
    turkish = TURKISH.search(line)
    if turkish:
        day, month, year = turkish.groups()
        return datetime.date(int(year), NAMED[month], int(day))
    iso = ISO.search(line)
    if iso:
        year, month, day = (int(part) for part in iso.groups())
        try:
            return datetime.date(year, month, day)
        except ValueError:
            return None
    return None


def load_bearing_dates(text: str) -> list[datetime.date]:
    """The dates on lines that date themselves, normalised.

    Free prose is not compared. Turkish writes "20 Ağustos'ta" where English
    writes "on 2026-08-20", and one of the two carries a year — a difference in
    notation, not in the record. Self-dating lines are marked in both languages
    and are the ones a claim rests on.
    """
    found = []
    for raw in text.splitlines():
        line = raw.strip()
        if not SELF_DATING.match(line):
            continue
        date = parse(line)
        if date is not None:
            found.append(date)
    return found


def git(*args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(REPOSITORY), *args],
        capture_output=True,
        text=True,
        check=False,
    ).stdout


@functools.cache
def commit_date(revision: str) -> datetime.date | None:
    out = git("log", "-1", "--date=short", "--format=%ad", revision).strip()
    try:
        return datetime.date.fromisoformat(out)
    except ValueError:
        return None


def introducing(line: str) -> tuple[datetime.date, str] | None:
    """The oldest commit whose diff added this exact text, on any branch.

    Not restricted to the file's current path: a rename would otherwise date the
    text to the day the directory scheme changed.

    The record databases are left out, and `--full-history` belongs to that. A path
    limit makes `git log` follow only one parent of a merge whose tree equals that
    parent's, so a side branch the merge discarded would no longer be asked.
    """
    out = git(
        *("log", "--all", "--full-history", "--reverse", "--date=short", "--format=%ad|%h"),
        *("-S", line, "--", ".", RECORDS_LEFT_OUT),
    )
    rows = [row for row in out.splitlines() if "|" in row]
    if not rows:
        return None
    written, sha = rows[0].split("|", 1)
    return datetime.date.fromisoformat(written), sha


def dated(text: str) -> list[tuple[str, tuple[str, datetime.date]]]:
    """Every self-dating line of a text with its marker and date, in reading order."""
    found = []
    for raw in text.splitlines():
        line = raw.strip()
        marker = SELF_DATING.match(line)
        date = parse(line) if marker else None
        if marker and date is not None:
            found.append((line, (marker.group(0).strip("#*_ "), date)))
    return found


def before_the_edit(relative: str, line: str, edit: str) -> str | None:
    """The dated line a style edit replaced with `line`.

    None when the edit changed the file's dated lines in any way but their wording.
    """
    old, new = (dated(git("show", f"{at}:{relative}")) for at in (f"{edit}^", edit))
    if [key for _, key in old] != [key for _, key in new]:
        return None
    return next((was for (was, _), (now, _) in zip(old, new, strict=True) if now == line), None)


def origin_of(relative: str, line: str) -> tuple[datetime.date, str] | None:
    """The commit that wrote a dated line, looking through a declared style edit."""
    origin = introducing(line)
    if origin is None:
        return None
    edit = next((e for e in STYLE_EDITS if e.startswith(origin[1])), None)
    earlier = before_the_edit(relative, line, edit) if edit else None
    return introducing(earlier) if earlier else origin


def corrected_by(lines: list[str], index: int, claimed: datetime.date) -> str | None:
    """A correction note below this line naming a commit dated as claimed."""
    window = "\n".join(lines[index : index + LOOKAHEAD])
    if not CORRECTION.search(window):
        return None
    for sha in COMMIT.findall(window):
        if commit_date(sha) == claimed:
            return sha
    return None


def self_dating_lines() -> list[tuple[str, list[str], int, str, datetime.date]]:
    """Every line of a tracked source document that dates itself, in reading order."""
    # Asked once. One `git ls-files` per file took most of a minute where the working
    # directory holds a few thousand untracked logs.
    tracked = set(git("ls-files", "-z").split("\0"))
    found = []
    for path in sorted(REPOSITORY.rglob("*.md")):
        if any(part in (".git", "vendor", "node_modules", ".venv") for part in path.parts):
            continue
        relative = path.relative_to(REPOSITORY).as_posix()
        if relative not in tracked:
            continue
        # A translation carries its source's dates; its own commit proves nothing.
        if relative.endswith(".en.md"):
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for index, raw in enumerate(lines):
            line = raw.strip()
            if not SELF_DATING.match(line):
                continue
            claimed = parse(line)
            if claimed is None:
                continue
            found.append((relative, lines, index, line, claimed))
    return found


def main() -> None:
    accepted: list[str] = []
    problems: list[str] = []

    claims = self_dating_lines()
    checked = len(claims)
    with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
        origins = list(pool.map(lambda c: origin_of(c[0], c[3]), claims))
    for (relative, lines, index, line, claimed), origin in zip(claims, origins, strict=True):
        if origin is None:
            problems.append(
                f"{relative}:{index + 1} no commit adds this line; it is uncommitted "
                f"or was rewritten: {line[:60]}"
            )
            continue
        written, sha = origin
        if written == claimed:
            continue
        rescue = corrected_by(lines, index, claimed)
        if rescue:
            accepted.append(
                f"{relative}:{index + 1} says {claimed}, commit {sha} is {written}, "
                f"correction note names {rescue} ({claimed})"
            )
            continue
        problems.append(
            f"{relative}:{index + 1} says {claimed} but commit {sha} that wrote it "
            f"is dated {written} ({(written - claimed).days:+d} days): {line[:60]}"
        )

    # The second half: a translation may not change a date.
    pairs = 0
    for source in sorted(REPOSITORY.rglob("*.tr.md")):
        translation = source.with_name(source.name[: -len(".tr.md")] + ".en.md")
        if not translation.exists():
            continue
        pairs += 1
        left = collections.Counter(load_bearing_dates(source.read_text(encoding="utf-8")))
        right = collections.Counter(load_bearing_dates(translation.read_text(encoding="utf-8")))
        name = source.relative_to(REPOSITORY).as_posix()
        for date in sorted(set(left) | set(right)):
            if left[date] != right[date]:
                problems.append(
                    f"{name}: a dated addendum says {date} {left[date]} time(s) in the "
                    f"source and {right[date]} time(s) in the translation"
                )

    print(f"self-dating lines checked: {checked}")
    print(f"bilingual pairs compared by date: {pairs}")
    if accepted:
        print(f"corrected, and the correction names its commit: {len(accepted)}")
        for line in accepted:
            print(f"  - {line}")

    if checked < FLOOR:
        print()
        sys.exit(
            f"only {checked} self-dating line(s) were found and the floor is {FLOOR}. "
            "The documents' shape changed and this parser no longer reads them; it "
            "declines rather than reporting that every date holds."
        )

    print()
    if not problems:
        print(f"every dated addendum matches the commit that wrote it ({checked} checked)")
        return
    print(f"{len(problems)} DATE(S) THE RECORD DOES NOT CONFIRM, out of {checked}:")
    for line in problems:
        print(f"  - {line}")
    sys.exit(1)


if __name__ == "__main__":
    main()
