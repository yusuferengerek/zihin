"""Pins the shape of the date sweep over dated addenda.

The sweep's failure mode is silence: markers that stop matching examine nothing
and report that every date holds. That is the class K-103 recorded, and the
remedy is the same one — pin the shape, and prove the floor fires.

The second thing pinned here is the escape hatch. A corrected date can never
match its own commit, so the sweep accepts a mismatch when a correction note
names a commit dated as claimed. If that hatch widened to "a note is enough",
any wrong date could be silenced by writing the words next to it.

The third is what the history queries read. They leave the record databases out
(K-235), and they must still ask every branch and every side of a merge.
"""

from __future__ import annotations

import datetime
import importlib.util
import os
import pathlib
import subprocess
import sys

import pytest

REPOSITORY = pathlib.Path(__file__).resolve().parents[1]


def _module():
    path = REPOSITORY / "scripts/check_dates.py"
    spec = importlib.util.spec_from_file_location("check_dates", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_dates"] = module
    spec.loader.exec_module(module)
    return module


def test_a_turkish_addendum_dates_itself() -> None:
    module = _module()
    line = "### Ek — 25 Ağustos 2026: eksene beşinci nokta"
    assert module.SELF_DATING.match(line)
    assert module.parse(line) == datetime.date(2026, 8, 25)


def test_an_english_addendum_dates_itself_in_both_notations() -> None:
    module = _module()
    iso = "**Addendum, 2026-08-26 — a retroactive ceiling audit.** The rate"
    named = "**Closed, 18 August 2026.** The criterion was applied."
    assert module.SELF_DATING.match(iso) and module.parse(iso) == datetime.date(2026, 8, 26)
    assert module.SELF_DATING.match(named) and module.parse(named) == datetime.date(2026, 8, 18)


def test_an_event_date_is_not_a_self_dating_line() -> None:
    """ "The gate fired on 11 August" is written down later, by design."""
    module = _module()
    line = "**Bu kapı bir kez ateşledi: 11 Ağustos 2026.** Qwen2.5-Coder 1,5B"
    assert not module.SELF_DATING.match(line)


def test_a_correction_note_without_a_commit_rescues_nothing() -> None:
    module = _module()
    lines = [
        "### Ek — 25 Ağustos 2026: eksene beşinci nokta",
        "",
        "**Tarih düzeltmesi, 26 Ağustos 2026.** Bu ek önce başka türlü tarihlendi.",
    ]
    assert module.corrected_by(lines, 0, datetime.date(2026, 8, 25)) is None


def test_a_correction_note_naming_a_commit_of_another_date_rescues_nothing() -> None:
    """The named commit has to carry the claimed date; naming any commit is not enough."""
    module = _module()
    lines = [
        "### Ek — 25 Ağustos 2026: eksene beşinci nokta",
        "",
        "**Tarih düzeltmesi.** Bunu yazan commit `41f79ec`.",
    ]
    assert module.corrected_by(lines, 0, datetime.date(2026, 8, 25)) is None


def test_a_correction_note_naming_the_right_commit_rescues() -> None:
    module = _module()
    sha = "e2e40dd"
    claimed = module.commit_date(sha)
    if claimed is None:
        pytest.skip(
            "no git history here: a shallow checkout, or the CI simulation's copy, "
            "which carries the tracked files without `.git`. The sweep reads the "
            "record and belongs to `local_checks.sh` for exactly this reason."
        )
    lines = [
        f"### Ek — {claimed} : eksene beşinci nokta",
        "",
        f"**Tarih düzeltmesi.** Eki yazan commit `{sha}`.",
    ]
    assert module.corrected_by(lines, 0, claimed) == sha


def test_only_self_dating_lines_enter_the_pair_comparison() -> None:
    """Free prose differs in notation between the languages; that is not a defect."""
    module = _module()
    prose = "20 Ağustos 2026'da yayına girdi ve bu bir olay tarihi."
    addendum = "**Kapandı, 18 Ağustos 2026.** Ölçüt uygulandı."
    assert module.load_bearing_dates(prose) == []
    assert module.load_bearing_dates(addendum) == [datetime.date(2026, 8, 18)]


def test_the_floor_is_below_what_the_documents_carry() -> None:
    module = _module()
    assert 0 < module.FLOOR
    found = 0
    for path in REPOSITORY.rglob("*.md"):
        if any(part in (".git", "vendor", "node_modules", ".venv") for part in path.parts):
            continue
        if path.name.endswith(".en.md"):
            continue
        found += len(module.load_bearing_dates(path.read_text(encoding="utf-8")))
    assert found >= module.FLOOR, f"{found} self-dating lines found, floor is {module.FLOOR}"


def test_an_english_correction_dates_itself() -> None:
    """The English word for "Düzeltme" is a marker; it was missing once."""
    module = _module()
    line = "**Correction — 25 September 2026: this section's title was wrong.**"
    assert module.SELF_DATING.match(line)
    assert module.parse(line) == datetime.date(2026, 9, 25)


def test_every_marker_is_a_pair_and_both_halves_match() -> None:
    module = _module()
    for turkish, english in module.MARKERS:
        assert turkish and english
        assert module.SELF_DATING.match(f"**{turkish} — 1 Ocak 2026.** metin")
        plain = english.replace("(?:It )?", "").replace("[Hh]", "H")
        assert module.SELF_DATING.match(f"**{plain} — 1 January 2026.** text"), english


# --- what the history queries read (K-235) --------------------------------------------

LINE = "**Ek — 5 Ocak 2026.** Bu satırı bir belge taşıyor."


@pytest.fixture
def history(tmp_path, monkeypatch):
    """An empty repository the module reads, and a commit function that sets the day."""
    module = _module()
    monkeypatch.setattr(module, "REPOSITORY", tmp_path)

    def git(*args: str, day: int = 1) -> str:
        stamp = f"2026-01-{day:02d}T12:00:00+0000"
        identity = {"NAME": "test", "EMAIL": "test@example.invalid", "DATE": stamp}
        roles = {f"GIT_{r}_{k}": v for r in ("AUTHOR", "COMMITTER") for k, v in identity.items()}
        done = subprocess.run(
            ["git", "-C", str(tmp_path), *args],
            env={**os.environ, **roles},
            capture_output=True,
            text=True,
            check=True,
        )
        return done.stdout.strip()

    def commit(day: int, **files: str) -> str:
        for name, text in files.items():
            (tmp_path / name.replace("_", ".")).write_text(text, encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", f"day {day}", day=day)
        return git("rev-parse", "--short", "HEAD")

    git("init", "-q", "-b", "main")
    commit(1, start_md="başlangıç\n")
    return module, git, commit


def _january(day: int) -> datetime.date:
    return datetime.date(2026, 1, day)


def test_the_document_that_wrote_a_line_is_found_past_a_record_that_holds_it(history) -> None:
    """A record is written by a run: the same bytes in one are not the line being written."""
    module, _, commit = history
    commit(3, record_sqlite=f"SQLite format 3 {LINE}")
    written = commit(5, doc_md=f"{LINE}\n")
    assert module.introducing(LINE) == (_january(5), written)


def test_a_line_no_document_holds_has_no_origin(history) -> None:
    module, _, commit = history
    commit(3, record_sqlite=f"SQLite format 3 {LINE}")
    assert module.introducing(LINE) is None


def test_a_line_written_on_a_side_branch_a_merge_discarded_is_found(history) -> None:
    """The path limit alone would follow `main` past the merge and answer the 9th."""
    module, git, commit = history
    git("checkout", "-q", "-b", "side")
    written = commit(5, doc_md=f"{LINE}\n")
    git("checkout", "-q", "main")
    commit(6, start_md="ana dal\n")
    git("merge", "-q", "-s", "ours", "-m", "discards the side", "side", day=7)
    git("branch", "-q", "-D", "side")
    commit(9, doc_md=f"{LINE}\n")
    assert module.introducing(LINE) == (_january(5), written)


def test_a_line_written_first_on_a_branch_never_merged_is_found(history) -> None:
    module, git, commit = history
    git("checkout", "-q", "-b", "side")
    written = commit(5, doc_md=f"{LINE}\n")
    git("checkout", "-q", "main")
    commit(9, doc_md=f"{LINE}\n")
    assert module.introducing(LINE) == (_january(5), written)


def test_a_line_keeps_the_day_it_was_written_across_a_rename(history) -> None:
    module, git, commit = history
    written = commit(5, doc_md=f"{LINE}\n")
    git("mv", "doc.md", "renamed.md")
    commit(8)
    assert module.introducing(LINE) == (_january(5), written)


def test_the_sweep_reads_tracked_documents_only_and_judges_each_line(history, capsys) -> None:
    """The verdict over a whole tree: one line that holds, one false date, one uncommitted."""
    module, _, commit = history
    wrong_day = "**Ek — 2 Ocak 2026.** Yanlış günle tarihlenmiş."
    commit(5, doc_md=f"{LINE}\n\n{wrong_day}\n")
    (module.REPOSITORY / "untracked.md").write_text("**Ek — 4 Ocak 2026.** İzlenmiyor.\n")
    document = module.REPOSITORY / "doc.md"
    document.write_text(document.read_text() + "\n**Ek — 5 Ocak 2026.** Commit'lenmemiş.\n")
    module.FLOOR = 1
    with pytest.raises(SystemExit) as stopped:
        module.main()
    assert stopped.value.code == 1
    out = capsys.readouterr().out
    assert "self-dating lines checked: 3" in out
    assert "2 DATE(S) THE RECORD DOES NOT CONFIRM, out of 3:" in out
    assert "doc.md:3 says 2026-01-02 but commit" in out and "(+3 days)" in out
    assert "doc.md:5 no commit adds this line" in out
    assert "untracked.md" not in out


# --- a declared style edit (K-244) -------------------------------------------------------

REWORDED = "**Ek, 5 Ocak 2026.** Satırın yazımı düzeltildi."
OTHER = "**Kapandı, 5 Ocak 2026.** Ölçüt uygulandı."


def _judged(module, capsys) -> tuple[bool, str]:
    module.FLOOR = 1
    try:
        module.main()
    except SystemExit:
        return False, capsys.readouterr().out
    return True, capsys.readouterr().out


def _full(git, revision: str) -> str:
    return git("rev-parse", revision)


def test_a_reworded_line_keeps_its_date_only_through_the_declared_edit(history, capsys) -> None:
    module, git, commit = history
    commit(5, doc_md=f"{LINE}\n\n{OTHER}\n")
    edit = commit(9, doc_md=f"{REWORDED}\n\n{OTHER}\n")
    held, out = _judged(module, capsys)
    assert not held and "says 2026-01-05 but commit" in out
    module.STYLE_EDITS = (_full(git, edit),)
    held, out = _judged(module, capsys)
    assert held, out


def test_a_false_date_is_not_hidden_by_the_edit_that_reworded_it(history, capsys) -> None:
    """The line said the 2nd and was written on the 5th, before the edit and after it."""
    module, git, commit = history
    commit(5, doc_md="**Ek — 2 Ocak 2026.** Yanlış gün.\n")
    edit = commit(9, doc_md="**Ek, 2 Ocak 2026.** Gün yanlış.\n")
    module.STYLE_EDITS = (_full(git, edit),)
    held, out = _judged(module, capsys)
    assert not held and "(+3 days)" in out


@pytest.mark.parametrize(
    "after",
    [
        "**Ek, 4 Ocak 2026.** Satırın yazımı düzeltildi.\n\n{OTHER}\n",
        "{REWORDED}\n",
        "{REWORDED}\n\n{OTHER}\n\n**Ek, 5 Ocak 2026.** Sonradan eklenen satır.\n",
        "{OTHER} \n\n{REWORDED}\n",
        "**Düzeltme, 5 Ocak 2026.** Satırın yazımı düzeltildi.\n\n{OTHER}\n",
    ],
    ids=["date changed", "line dropped", "line added", "order changed", "marker changed"],
)
def test_an_edit_that_changed_a_dated_line_is_not_looked_through(history, capsys, after) -> None:
    module, git, commit = history
    commit(5, doc_md=f"{LINE}\n\n{OTHER}\n")
    edit = commit(9, doc_md=after.format(REWORDED=REWORDED, OTHER=OTHER))
    module.STYLE_EDITS = (_full(git, edit),)
    held, out = _judged(module, capsys)
    assert not held, out
    assert "that wrote it is dated 2026-01-09" in out
