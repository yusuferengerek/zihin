"""Builds the map at the top of the limitations document, and checks it stays true.

**Why a map.** The document carries 55 records over 1700 lines. A reader handed
it starts at S-01 and walks. Which limits are still open, which were closed, and
which claim each one bounds — none of that is visible without reading the whole
thing, and it is the document named in the delivery list.

**Why generated rather than written.** A hand-kept index is a second source of
truth, and this repository has measured what that costs: the decision CSV carried
"Karar." as thirty rationale summaries because a projection drifted from its
source and nothing objected (K-103). The map is derived from the document, and
`--check` fails when the two disagree.

**Three fields, all read from what is already written.**

*Status* comes from the heading: struck through, or carrying CLOSED/FIXED/SOLVED,
means closed. No new syntax enters the document.

*Axis* comes from the first blockquote under the heading — `> **İddiayı
sınırlıyor.** <claim>`, `> **Kapsam.** <what it records>`, or
`> **Sınıflandırılmadı.** <why>`. The operational test is that a record counts as
claim-limiting only when the claim it bounds is named; without a name it is scope
(K-107). A closed record's axis is not asked: a closed limitation bounds nothing,
so the column shows a dash rather than an omission.

*Closure class* comes from the second blockquote — `> **Kapanma sınıfı.**
<label> — <one line>` — and answers one question: whose hands is the work that
would close this record in. Upstream, hardware and the frozen scaffold are
`Dış olgu`; a measurement whose answer is the constraint itself is `Ölçüldü`; a
planned measurement or build of our own is `Sonraki tur`; an event in our own
history that no work undoes is `Kalıcı kayıt`. Only the third can close, so the
count of it is the share of the document that is provisional — the reason the
field is worth generating rather than leaving in a report that closes.

The first three labels were declared by a sweep over fifteen records. `Kalıcı
kayıt` appeared when the same test was applied to all thirty-nine and two of them
fit none of the three, which is the branch K-104 requires a pre-declared table to
carry.

**`(özgün metin)` is an appendix, not a record.** When a limitation is closed the
original text is kept below it under the same identifier rather than deleted. It
is folded into its record instead of being counted twice.

Usage:

    uv run python scripts/build_limitations_index.py           # writes the map
    uv run python scripts/build_limitations_index.py --check   # fails if stale
"""

from __future__ import annotations

import pathlib
import re
import sys

REPOSITORY = pathlib.Path(__file__).resolve().parents[1]
SOURCE = REPOSITORY / "docs/09-limitations.tr.md"
TRANSLATION = REPOSITORY / "docs/09-limitations.en.md"

EN_CLAIM = re.compile(r"^> \*\*Bounds a claim\.\*\* (.+)$", re.M)
STATUS_EN = {"açık": "open", "kapandı": "closed"}
AXIS_EN = {
    "sınırlıyor": "bounds",
    "kapsam": "scope",
    "sınıflandırılmadı": "unclassified",
    "işaretsiz": "unmarked",
    "-": "-",
}
CLOSURE_EN = {
    "Dış olgu": "External fact",
    "Ölçüldü": "Measured",
    "Sonraki tur": "Next round",
    "Kalıcı kayıt": "Permanent record",
    "işaretsiz": "unmarked",
    "-": "-",
}

BEGIN = "<!-- HARITA BASLANGIC: uretilmis, elle duzenlenmiyor -->"
END = "<!-- HARITA BITIS -->"
CLAIMS_BEGIN = "<!-- IDDIA HARITASI BASLANGIC: uretilmis, elle duzenlenmiyor -->"
CLAIMS_END = "<!-- IDDIA HARITASI BITIS -->"

HEADING = re.compile(r"^## (.+)$", re.M)
IDENTIFIER = re.compile(r"(S-\d+)")
AXIS = re.compile(r"^> \*\*(İddiayı sınırlıyor|Kapsam|Sınıflandırılmadı)\.\*\*", re.M)
CLAIM = re.compile(r"^> \*\*İddiayı sınırlıyor\.\*\* (.+)$", re.M)
AXIS_SHORT = {
    "İddiayı sınırlıyor": "sınırlıyor",
    "Kapsam": "kapsam",
    "Sınıflandırılmadı": "sınıflandırılmadı",
}
CLOSURE = re.compile(r"^> \*\*Kapanma sınıfı\.\*\* ([^:]+):", re.M)
CLOSURE_LABELS = ("Dış olgu", "Ölçüldü", "Sonraki tur", "Kalıcı kayıt")
CLOSED_WORDS = ("KAPANDI", "DÜZELTİLDİ", "ÇÖZÜLDÜ", "KAPATILDI")
# What follows the title in a closed record's heading: `~~S-94: title~~ KAPANDI: why`
# or `S-53: title. DÜZELTİLDİ`, and the English words in the translation.
CLOSING = re.compile(
    r"(?:~~|\.) (?:" + "|".join((*CLOSED_WORDS, "CLOSED", "FIXED", "SOLVED")) + r")\b"
)


def titled(heading: str) -> str:
    """A record's title: the heading without its identifier and its closing words."""
    return CLOSING.split(heading.split(": ", 1)[-1])[0].strip(" ~")


def bodies(text: str) -> dict[str, str]:
    """The text under each record's heading, keyed by identifier."""
    found: dict[str, str] = {}
    for block in text.split("\n## ")[1:]:
        heading = block.split("\n", 1)[0]
        if "(özgün metin)" in heading:
            continue
        match = IDENTIFIER.search(heading)
        if match:
            found.setdefault(match.group(1), block)
    return found


def records(text: str) -> list[tuple[str, str, str, str]]:
    """(identifier, title, status, axis, closure) per record, appendices folded in."""
    under = bodies(text)
    found = []
    seen = set()
    for heading in HEADING.findall(text):
        if "(özgün metin)" in heading:
            continue
        match = IDENTIFIER.search(heading)
        if not match:
            continue
        identifier = match.group(1)
        if identifier in seen:
            continue
        seen.add(identifier)
        struck = heading.startswith("~~") and heading.rstrip().endswith("~~")
        closed = struck or any(word in heading for word in CLOSED_WORDS)
        title = titled(heading)
        if closed:
            axis = closure = "-"
        else:
            body = under.get(identifier, "")
            found_axis = AXIS.search(body)
            axis = AXIS_SHORT[found_axis.group(1)] if found_axis else "işaretsiz"
            found_closure = CLOSURE.search(body)
            closure = found_closure.group(1).strip() if found_closure else "işaretsiz"
            if closure not in CLOSURE_LABELS and closure != "işaretsiz":
                raise SystemExit(f"{identifier}: unknown closure class {closure!r}")
        found.append((identifier, title, "kapandı" if closed else "açık", axis, closure))
    return found


def table(found: list[tuple[str, str, str, str, str]]) -> str:
    open_count = sum(1 for r in found if r[2] == "açık")
    limiting = sum(1 for r in found if r[3] == "sınırlıyor")
    scope = sum(1 for r in found if r[3] == "kapsam")
    unclassified = sum(1 for r in found if r[3] == "sınıflandırılmadı")
    unmarked = sum(1 for r in found if r[3] == "işaretsiz")
    by_class = {label: sum(1 for r in found if r[4] == label) for label in CLOSURE_LABELS}
    unclassed = sum(1 for r in found if r[4] == "işaretsiz")
    provisional = by_class["Sonraki tur"]
    lines = [
        BEGIN,
        "",
        f"{len(found)} sınırlama var, {open_count} tanesi açık ve {len(found) - open_count} "
        "tanesi kapalı. Tabloyu `scripts/build_limitations_index.py` üretiyor. Bir kayda "
        "gitmek için kimliğini arayın.",
        "",
        f"Açık maddelerin {limiting} tanesi bir iddiayı sınırlıyor, {scope} tanesi kapsamla "
        f"ilgili, {unclassified} tanesi sınıflandırılmadı, {unmarked} tanesi işaretsiz. Eksen, "
        "kaydın başlığı altındaki ilk alıntı satırından okunuyor. Bir madde ancak sınırladığı "
        "iddianın adını veriyorsa 'sınırlıyor' sayılıyor (K-107).",
        "",
        f"Kapanma sınıfına göre {by_class['Dış olgu']} madde dış olgu, {by_class['Ölçüldü']} "
        f"madde ölçülmüş ve kısıtı gerçek çıkmış, {provisional} madde sonraki tura kalmış, "
        f"{by_class['Kalıcı kayıt']} madde kalıcı kayıt, {unclassed} madde sınıfsız. Sınıfı "
        "belirleyen soru, kaydı kapatacak işin kimin elinde olduğu. Yalnız sonraki tura "
        f"kalanlar kapanabilir. Bu yüzden {open_count} açık maddenin {provisional} tanesi "
        f"geçici, {open_count - provisional} tanesi kalıcı.",
        "",
        "| | Sınırlama | Durum | Eksen | Kapanma |",
        "|---|---|---|---|---|",
    ]
    for identifier, title, status, axis, closure in sorted(
        found, key=lambda r: int(r[0].split("-")[1])
    ):
        mark = "" if status == "açık" else "~~"
        lines.append(f"| `{identifier}` | {mark}{title}{mark} | {status} | {axis} | {closure} |")
    lines += ["", END]
    return "\n".join(lines)


def claims(text: str) -> dict[str, list[str]]:
    """Which limitations bound each claim: the map read the other way round.

    The limitation-keyed table answers "what does this record bound". A
    presentation needs the inverse: how many limitations stand under a claim. A
    claim carrying eight of them is barely a claim, and that is only visible from
    this side.

    The key is the text before the first colon in the marker, so two records
    naming `K-51` land on the same claim whatever they say after it.
    """
    grouped: dict[str, list[str]] = {}
    for identifier, block in bodies(text).items():
        heading = block.split("\n", 1)[0]
        struck = heading.startswith("~~") and heading.rstrip().endswith("~~")
        if struck or any(word in heading for word in CLOSED_WORDS):
            continue
        match = CLAIM.search(block)
        if not match:
            continue
        key = match.group(1).split(": ")[0].strip().rstrip(".,")
        grouped.setdefault(key, []).append(identifier)
    return {k: sorted(v, key=lambda s: int(s.split("-")[1])) for k, v in grouped.items()}


def claims_table(grouped: dict[str, list[str]]) -> str:
    total = sum(len(v) for v in grouped.values())
    lines = [
        CLAIMS_BEGIN,
        "",
        f"Bu tablo, yukarıdaki {total} sınırlamayı bağlı oldukları {len(grouped)} iddiaya göre "
        "gruplar. Bir iddianın altında sınırlama ne kadar çoksa iddia o kadar zayıftır. Tablo "
        "da aynı betikle üretiliyor (K-107).",
        "",
        "| İddia | Sınırlama | Kimlikler |",
        "|---|---|---|",
    ]
    for key, identifiers in sorted(grouped.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        joined = ", ".join(f"`{i}`" for i in identifiers)
        lines.append(f"| {key} | {len(identifiers)} | {joined} |")
    lines += ["", CLAIMS_END]
    return "\n".join(lines)


def with_claims(text: str) -> str:
    """The claim-keyed table, written under the limitation-keyed one."""
    new = claims_table(claims(text))
    if CLAIMS_BEGIN in text and CLAIMS_END in text:
        head, _, rest = text.partition(CLAIMS_BEGIN)
        _, _, tail = rest.partition(CLAIMS_END)
        return head + new + tail
    head, separator, tail = text.partition(END)
    return head + separator + "\n\n" + new + tail


def english_titles(text: str) -> dict[str, str]:
    """Record titles as the translation words them, keyed by identifier.

    The map's structure is read from the Turkish source — it is the source, and
    parsing one document keeps one parser. Only the wording is taken from the
    translation, so the English map reads as English without a second parser
    drifting from the first.
    """
    found: dict[str, str] = {}
    for heading in HEADING.findall(text):
        if "(original text)" in heading:
            continue
        match = IDENTIFIER.search(heading)
        if not match or match.group(1) in found:
            continue
        found[match.group(1)] = titled(heading)
    return found


def english_claims(text: str, wanted: set[str]) -> dict[str, list[str]]:
    """The claim-keyed map in English, restricted to the records still open."""
    grouped: dict[str, list[str]] = {}
    for identifier, block in bodies(text).items():
        if identifier not in wanted:
            continue
        match = EN_CLAIM.search(block)
        if not match:
            continue
        key = match.group(1).split(": ")[0].strip().rstrip(".,")
        grouped.setdefault(key, []).append(identifier)
    return {k: sorted(v, key=lambda s: int(s.split("-")[1])) for k, v in grouped.items()}


def english_table(found: list[tuple[str, str, str, str, str]], titles: dict[str, str]) -> str:
    open_count = sum(1 for r in found if r[2] == "açık")
    by_class = {label: sum(1 for r in found if r[4] == label) for label in CLOSURE_LABELS}
    provisional = by_class["Sonraki tur"]
    lines = [
        BEGIN,
        "",
        f"There are {len(found)} limitations, {open_count} open and {len(found) - open_count} "
        "closed. `scripts/build_limitations_index.py` generates the table. Search for the "
        "identifier to reach a record.",
        "",
        f"Of the open items, {sum(1 for r in found if r[3] == 'sınırlıyor')} bound a claim and "
        f"{sum(1 for r in found if r[3] == 'kapsam')} concern scope. The axis is read from the "
        "first quoted line under the record's heading. An item counts as 'bounds' only when it "
        "names the claim it bounds (K-107).",
        "",
        f"By closure class, {by_class['Dış olgu']} items are external facts, "
        f"{by_class['Ölçüldü']} were measured and the constraint turned out real, {provisional} "
        f"wait for the next round and {by_class['Kalıcı kayıt']} are permanent records. The "
        "class depends on who could do the work that would close the record. Only the items "
        f"waiting for the next round can close, so {provisional} of the {open_count} open items "
        f"are provisional and {open_count - provisional} are permanent.",
        "",
        "| | Limitation | Status | Axis | Closure |",
        "|---|---|---|---|---|",
    ]
    for identifier, _, status, axis, closure in sorted(
        found, key=lambda r: int(r[0].split("-")[1])
    ):
        title = titles.get(identifier)
        if title is None:
            raise SystemExit(f"{identifier}: present in the source, absent from the translation")
        mark = "" if status == "açık" else "~~"
        lines.append(
            f"| `{identifier}` | {mark}{title}{mark} | {STATUS_EN[status]} | "
            f"{AXIS_EN[axis]} | {CLOSURE_EN[closure]} |"
        )
    lines += ["", END]
    return "\n".join(lines)


def english_claims_table(grouped: dict[str, list[str]]) -> str:
    total = sum(len(v) for v in grouped.values())
    lines = [
        CLAIMS_BEGIN,
        "",
        f"This table groups the {total} limitations above by the {len(grouped)} claims they "
        "bound. The more limitations a claim carries, the weaker it is. The same script "
        "generates it (K-107).",
        "",
        "| Claim | Limitations | Identifiers |",
        "|---|---|---|",
    ]
    for key, identifiers in sorted(grouped.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        joined = ", ".join(f"`{i}`" for i in identifiers)
        lines.append(f"| {key} | {len(identifiers)} | {joined} |")
    lines += ["", CLAIMS_END]
    return "\n".join(lines)


def between(text: str, begin: str, end: str, new: str) -> str:
    if begin not in text or end not in text:
        raise SystemExit(f"the translation has no {begin!r} markers")
    head, _, rest = text.partition(begin)
    _, _, tail = rest.partition(end)
    return head + new + tail


def rendered(text: str) -> str:
    """The document with the map in place, whether or not it had one."""
    new = table(records(text))
    if BEGIN in text and END in text:
        head, _, rest = text.partition(BEGIN)
        _, _, tail = rest.partition(END)
        return head + new + tail
    marker = "\n---\n"
    head, separator, tail = text.partition(marker)
    return head + "\n" + new + "\n" + separator + tail


def translated(text: str, source: str) -> str:
    """The English document with both generated blocks in place."""
    found = records(source)
    titles = english_titles(text)
    still_open = {r[0] for r in found if r[2] == "açık"}
    with_map = between(text, BEGIN, END, english_table(found, titles))
    return between(
        with_map, CLAIMS_BEGIN, CLAIMS_END, english_claims_table(english_claims(text, still_open))
    )


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    english = TRANSLATION.read_text(encoding="utf-8")
    updated = with_claims(rendered(text))
    updated_english = translated(english, text)
    found = records(text)
    if "--check" in sys.argv:
        if updated != text:
            sys.exit(
                f"{SOURCE.relative_to(REPOSITORY)}: the map is stale. "
                "Run scripts/build_limitations_index.py."
            )
        if updated_english != english:
            sys.exit(
                f"{TRANSLATION.relative_to(REPOSITORY)}: the map is stale. "
                "Run scripts/build_limitations_index.py."
            )
        print(f"limitations map: current in both languages, {len(found)} records")
        return
    SOURCE.write_text(updated, encoding="utf-8")
    TRANSLATION.write_text(updated_english, encoding="utf-8")
    open_count = sum(1 for r in found if r[2] == "açık")
    unmarked = sum(1 for r in found if r[3] == "işaretsiz")
    unclassed = sum(1 for r in found if r[4] == "işaretsiz")
    print(
        f"{SOURCE.relative_to(REPOSITORY)}: {len(found)} records, "
        f"{open_count} open, {unmarked} without an axis marker, "
        f"{unclassed} without a closure class"
    )


if __name__ == "__main__":
    main()
