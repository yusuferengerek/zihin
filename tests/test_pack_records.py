"""scripts/pack_records.py: a release bundle gives back the database it was made from.

The databases here are small ones made for the test. The bundles are real: they are packed
with AppWorld's packer and opened with the installed `appworld` command.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib
import re
import sqlite3
import sys

import pytest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("pack_records", SCRIPTS / "pack_records.py")
pack_records = importlib.util.module_from_spec(spec)
sys.modules["pack_records"] = pack_records
spec.loader.exec_module(pack_records)
build, restore_records = pack_records.build, pack_records.restore_records

NEVER = re.compile(r"(?!x)x")
DETECTORS = build.Detectors(routes=[NEVER, NEVER, NEVER], apis=None, windows={}, short={})
NAMES = [("Zorbel", re.compile(r"(?<![a-z0-9])zorbel(?![a-z0-9])"))]


@pytest.fixture
def database(tmp_path) -> bytes:
    path = tmp_path / "source.sqlite"
    connection = sqlite3.connect(path)
    with connection:
        connection.execute("CREATE TABLE episodes (episode_id INTEGER PRIMARY KEY, note TEXT)")
        connection.executemany("INSERT INTO episodes (note) VALUES (?)", [("a",), ("b",), ("c",)])
    connection.close()
    return path.read_bytes()


def _make(database: bytes, out: pathlib.Path, expected: str = "") -> dict:
    digest = expected or hashlib.sha256(database).hexdigest()
    return pack_records.make_bundle("r", database, digest, out, NAMES, DETECTORS)


def test_the_bundle_restores_the_database_and_the_entry_describes_both(database, tmp_path):
    out = tmp_path / "assets"
    entry = _make(database, out)
    assert entry["episodes"] == 3 and entry["bytes"] == len(database)
    assert entry["asset_sha256"] == hashlib.sha256((out / "r.bundle").read_bytes()).hexdigest()
    manifest = tmp_path / "MANIFEST.json"
    old = {**entry, "sha256": "0" * 64, "asset_sha256": "0" * 64, "episodes": 1}
    manifest.write_text(json.dumps({"comment": "kept", "databases": [old]}), encoding="utf-8")
    pack_records.update_manifest(manifest, entry)
    assert json.loads(manifest.read_text(encoding="utf-8")) == {
        "comment": "kept",
        "databases": [entry],
    }
    repository = tmp_path / "repository"
    repository.mkdir()
    done = restore_records.restore(repository, out, manifest)
    assert done.written == ["results/r.sqlite"]
    assert (repository / "results/r.sqlite").read_bytes() == database


def test_a_database_with_another_hash_is_not_packed(database, tmp_path):
    with pytest.raises(pack_records.PackError, match="expected 0000"):
        _make(database, tmp_path / "assets", expected="0" * 64)
    assert not (tmp_path / "assets").exists()


def test_an_existing_bundle_is_not_replaced(database, tmp_path):
    out = tmp_path / "assets"
    out.mkdir()
    (out / "r.bundle").write_bytes(b"published")
    with pytest.raises(pack_records.PackError, match="exists and is not replaced"):
        _make(database, out)
    assert (out / "r.bundle").read_bytes() == b"published"


def test_a_private_name_in_the_database_stops_the_packing(database, tmp_path):
    connection = sqlite3.connect(tmp_path / "source.sqlite")
    with connection:
        connection.execute("INSERT INTO episodes (note) VALUES (?)", ("met Zorbel today",))
    connection.close()
    with pytest.raises(build.BuildError, match="nothing was packed"):
        _make((tmp_path / "source.sqlite").read_bytes(), tmp_path / "assets")
    assert not (tmp_path / "assets").exists()


def test_a_name_the_manifest_does_not_list_is_refused(database, tmp_path):
    manifest = tmp_path / "MANIFEST.json"
    manifest.write_text(json.dumps({"databases": []}), encoding="utf-8")
    with pytest.raises(pack_records.PackError, match="lists r 0 times"):
        pack_records.update_manifest(manifest, {"name": "r"})
