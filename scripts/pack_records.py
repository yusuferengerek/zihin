"""Packs one record database from a git branch as a release bundle.

The record databases are published as encrypted assets of the public repository's
releases (K-194). This script makes such an asset. It reads the database from a commit,
normally the tip of the branch that carries the experiment's record, and checks its
sha256 against the one the caller gives. It then scans the database for private names and
packs it with the packer and constants of the pinned AppWorld version, which the public
build uses for its derived data as well.

Before the bundle is written to the output directory it is opened with the installed
`appworld unpack`, and the restored file has to match the source byte for byte. An
existing file in the output directory is never replaced.

With `--write-manifest` the database's entry in `records/MANIFEST.json` is updated: the
restored file's size, sha256 and episode count, and the sha256 of the bundle. Two packings
of the same database give different bundles, so the entry belongs to the one bundle that
is going to be published.

The name list is one of the public build's private inputs. The script therefore runs only
in the archive.

Usage:

    uv run python scripts/pack_records.py zihin-3 --ref <the results branch> \\
        --sha256 <sha256 of the database> --out <directory> [--write-manifest]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import build_public_tree as build
import restore_records

REPOSITORY = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = REPOSITORY / "records" / "MANIFEST.json"


class PackError(Exception):
    """The database is not the expected one, or the bundle does not give it back."""


def episode_count(database: pathlib.Path) -> int:
    connection = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    try:
        return connection.execute("SELECT COUNT(*) FROM episodes").fetchone()[0]
    finally:
        connection.close()


def make_bundle(
    name: str, data: bytes, expected: str, out: pathlib.Path, names, detectors
) -> dict[str, object]:
    """Writes `<out>/<name>.bundle` and returns the manifest entry that describes it."""
    found = build.sha256_bytes(data)
    if found != expected:
        raise PackError(f"the database's sha256 is {found}, expected {expected}")
    target = out / f"{name}.bundle"
    if target.exists():
        raise PackError(f"{target} exists and is not replaced")
    relative = f"{restore_records.RESULTS}/{name}.sqlite"
    with tempfile.TemporaryDirectory() as scratch:
        root = pathlib.Path(scratch)
        packed = root / target.name
        build.seal({relative: data}, names, detectors, packed, name=name)
        restored = restore_records.unpack(packed, name, root) / relative
        if not restored.is_file() or restored.read_bytes() != data:
            raise PackError(f"{target.name} does not give {relative} back")
        episodes = episode_count(restored)
        out.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as handle:
            handle.write(packed.read_bytes())
    return {
        "asset": target.name,
        "asset_sha256": restore_records.sha256(target),
        "name": name,
        "path": relative,
        "sha256": found,
        "bytes": len(data),
        "episodes": episodes,
    }


def update_manifest(path: pathlib.Path, entry: dict[str, object]) -> None:
    """Replaces the entry of the same name; a name the manifest does not list is refused."""
    data = json.loads(path.read_text(encoding="utf-8"))
    at = [i for i, listed in enumerate(data["databases"]) if listed["name"] == entry["name"]]
    if len(at) != 1:
        raise PackError(f"{path} lists {entry['name']} {len(at)} times")
    data["databases"][at[0]] = entry
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    restore_records.read_manifest(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("name", help="the database's name, for example zihin-3")
    parser.add_argument("--ref", required=True, help="the commit or branch that carries it")
    parser.add_argument("--sha256", required=True, help="the sha256 the database must have")
    parser.add_argument("--out", required=True, type=pathlib.Path, help="where the bundle goes")
    parser.add_argument("--write-manifest", action="store_true")
    parser.add_argument("--appworld-data", default=str(REPOSITORY / "data"))
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(REPOSITORY):
        sys.exit("FAILED: the bundle is a release asset, so --out must be outside the repository")
    try:
        build.check_appworld()
        commit = build.resolve_commit(args.ref)
        data = build.git("cat-file", "blob", f"{commit}:results/{args.name}.sqlite")
        entry = make_bundle(
            args.name,
            data,
            args.sha256,
            args.out,
            build.load_names(build.TEMPLATES / "private-names.txt"),
            build.build_detectors(pathlib.Path(args.appworld_data)),
        )
        if args.write_manifest:
            update_manifest(MANIFEST, entry)
    except (PackError, build.BuildError, restore_records.RestoreError, OSError) as error:
        sys.exit(f"FAILED: {error}")
    print(f"source {commit}:{entry['path']}")
    print(
        f"database sha256 {entry['sha256']}, {entry['bytes']} bytes, {entry['episodes']} episodes"
    )
    print(f"bundle {args.out / entry['asset']} sha256 {entry['asset_sha256']}")


if __name__ == "__main__":
    main()
