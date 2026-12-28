"""The identifier check of the documents: which tokens it asks about.

A document names a record by its commit hash or its SHA-256 digest. Neither is a name in
the code, and both can look like one: a digest that starts and ends in a letter matched
the shape of an identifier and was reported as resolving nowhere (K-235). The rule knows
both by their shape, and only by their exact lengths, so a stale name still surfaces.
"""

from __future__ import annotations

import importlib.util
import pathlib
import re
import sys

import pytest

REPOSITORY = pathlib.Path(__file__).resolve().parents[1]
# Starts and ends in a letter, so neither the identifier shape nor the trailing-digit rule
# sets it aside before the digest rule is asked.
HEX = "e" + "0123456789abcdef" * 5


@pytest.fixture
def unresolved(tmp_path, monkeypatch):
    """The tokens the check reports for one document holding these code spans."""
    spec = importlib.util.spec_from_file_location(
        "check_docs_parity", REPOSITORY / "scripts/check_docs_parity.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_docs_parity"] = module
    spec.loader.exec_module(module)
    known = module.source_identifiers()
    document = tmp_path / "docs.md"
    monkeypatch.setattr(module, "REPOSITORY", tmp_path)
    monkeypatch.setattr(module, "documents", lambda: [document])
    monkeypatch.setattr(module, "source_identifiers", lambda: known)

    def ask(*tokens: str) -> list[str]:
        document.write_text(" ".join(f"`{token}`" for token in tokens), encoding="utf-8")
        return [re.search(r"`(.+)`", problem).group(1) for problem in module.identifier_problems()]

    ask.module = module
    return ask


def _letter_ended(length: int) -> str:
    return HEX[: length - 1] + "a"


@pytest.mark.parametrize("length", [7, 40, 64])
def test_a_commit_hash_and_a_digest_are_not_names(unresolved, length) -> None:
    assert unresolved(_letter_ended(length)) == []


@pytest.mark.parametrize("length", [41, 63, 65])
def test_hexadecimal_of_another_length_is_still_asked_about(unresolved, length) -> None:
    token = _letter_ended(length)
    assert unresolved(token) == [token]


def test_sixty_four_characters_that_are_not_hexadecimal_are_still_asked_about(unresolved) -> None:
    token = _letter_ended(64).replace("0", "g", 1)
    assert len(token) == 64
    assert unresolved(token) == [token]


def test_a_stale_name_beside_a_digest_is_reported(unresolved) -> None:
    stale = "a_name_no_file_" + "carries"
    assert unresolved(_letter_ended(64), stale) == [stale]


def test_no_digest_is_listed_by_hand(unresolved) -> None:
    listed = unresolved.module.FOREIGN_IDENTIFIERS
    assert not [name for name in listed if re.fullmatch(r"[0-9a-f]{40,}", name)]
