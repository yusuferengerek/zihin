"""The Colab path runs on the uv slice 1 ran on, and records what it found (K-217, S-89).

The Colab image brings its own uv, and no step installed one. On 2026-11-23 it was
0.13.4, outside the project's `uv_build` bound. The bootstrap now reads the pinned
version from `zihin.declared`, replaces a different uv with pip, and stops when the uv
on PATH still differs. The blocks run here with a PATH of stand-ins, so the found,
the replaced, the absent and the still-different uv are each exercised without
installing anything.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from zihin.declared import COLAB_UV_VERSION

REPOSITORY = Path(__file__).resolve().parents[1]
COLAB = REPOSITORY / "scripts/colab_bootstrap.sh"
PORTABLE = REPOSITORY / "scripts/bootstrap_repo.sh"
PRELUDE = "set -Eeuo pipefail\nfail() { printf 'FAILED: %s\\n' \"$*\" >&2; exit 1; }\n"
PIN = COLAB_UV_VERSION
WARNING = (
    'warning: `build_system.requires = ["uv-build>=0.11.28,<0.12"]` does not contain the '
    f"current uv version {PIN}"
)


def _block(name: str) -> str:
    text = COLAB.read_text(encoding="utf-8")
    return text[text.index(f"# >>> {name}") : text.index(f"# <<< {name}")]


def _stand_in_uv(path: Path, version: str) -> None:
    path.write_text(f'#!/bin/sh\necho "uv {version} (stand-in)"\n', encoding="utf-8")
    path.chmod(0o755)


def _pin(tmp_path: Path, *, found: str | None, installs: str | None, pip_fails: bool = False):
    """Runs the pin block with a stand-in uv and a python3 whose `-m pip` is a stand-in."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for tool in ("awk",):
        (bin_dir / tool).symlink_to(shutil.which(tool))
    if found is not None:
        _stand_in_uv(bin_dir / "uv", found)
    ready = tmp_path / "uv.ready"
    if installs is not None:
        _stand_in_uv(ready, installs)
    log = tmp_path / "pip.log"
    body = f'#!/bin/sh\nif [ "$1" = "-m" ] && [ "$2" = "pip" ]; then\n  echo "$@" >> "{log}"\n'
    if pip_fails:
        body += '  echo "ERROR: No matching distribution" >&2\n  exit 1\n'
    elif installs is not None:
        body += f'  {shutil.which("cp")} "{ready}" "{bin_dir}/uv"\n'
    body += f'  exit 0\nfi\nexec "{sys.executable}" "$@"\n'
    (bin_dir / "python3").write_text(body, encoding="utf-8")
    (bin_dir / "python3").chmod(0o755)
    done = subprocess.run(
        [shutil.which("bash"), "-c", PRELUDE + _block("uv pin")],
        cwd=REPOSITORY,
        env={"PATH": str(bin_dir), "HOME": str(tmp_path)},
        capture_output=True,
        text=True,
        timeout=60,
    )
    calls = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return done, calls


def test_the_pinned_uv_is_left_alone(tmp_path) -> None:
    done, calls = _pin(tmp_path, found=PIN, installs=None)
    assert done.returncode == 0, done.stderr
    assert calls == []
    assert f"uv: {PIN} at " in done.stdout


def test_another_uv_is_replaced_with_the_pinned_one(tmp_path) -> None:
    done, calls = _pin(tmp_path, found="0.14.0", installs=PIN)
    assert done.returncode == 0, done.stderr
    assert calls == [f"-m pip install -q uv=={PIN}"]
    assert f"uv: found 0.14.0, pinned {PIN}" in done.stdout
    assert f"uv: {PIN} at " in done.stdout


def test_an_absent_uv_is_installed(tmp_path) -> None:
    done, calls = _pin(tmp_path, found=None, installs=PIN)
    assert done.returncode == 0, done.stderr
    assert calls == [f"-m pip install -q uv=={PIN}"]
    assert f"uv: found none, pinned {PIN}" in done.stdout


def test_a_uv_that_still_differs_stops_the_session(tmp_path) -> None:
    """pip answered, and the uv on PATH is still another one: another copy comes first."""
    done, calls = _pin(tmp_path, found="0.14.0", installs="0.14.0")
    assert done.returncode == 1
    assert calls == [f"-m pip install -q uv=={PIN}"]
    assert "FAILED: uv on PATH is 0.14.0" in done.stderr
    assert f"the pin is {PIN}" in done.stderr
    assert f"uv: {PIN} at " not in done.stdout


def test_a_failed_install_stops_the_session(tmp_path) -> None:
    done, calls = _pin(tmp_path, found="0.14.0", installs=None, pip_fails=True)
    assert done.returncode == 1
    assert f"FAILED: pip could not install uv {PIN}" in done.stderr


def test_the_pin_is_declared_once() -> None:
    """The bootstrap reads the version; it never spells it."""
    assert "from zihin.declared import COLAB_UV_VERSION" in _block("uv pin")
    for script in (COLAB, PORTABLE):
        assert PIN not in script.read_text(encoding="utf-8"), script.name


def test_the_pin_runs_before_the_portable_bootstrap() -> None:
    text = COLAB.read_text(encoding="utf-8")
    assert (
        text.index('step "C2. Git LFS"')
        < text.index('step "C3. uv"')
        < text.index('step "D. Portable bootstrap"')
    )


INSTALLS_UV = re.compile(r"install(\s+-\S+)*\s+[\"']?uv(==|[\"']?\s|[\"']?$)")


def test_the_workstation_path_is_not_pinned() -> None:
    """The portable bootstrap names uv and installs none; the Colab block installs one."""
    assert INSTALLS_UV.search(_block("uv pin"))
    text = PORTABLE.read_text(encoding="utf-8")
    commands = [line for line in text.splitlines() if not line.lstrip().startswith("#")]
    assert not [line for line in commands if INSTALLS_UV.search(line)]
    assert "COLAB_UV_VERSION" not in text


def _record(tmp_path: Path, **values: str) -> dict:
    environment = {
        **os.environ,
        "WORKDIR": str(tmp_path),
        "BOOTSTRAP_STARTED": "0",
        "MODEL_TAG": "m",
        "PULL_SECONDS": "40",
        "CACHE_AFTER": "1",
        "STEP_TIMINGS": "",
        **values,
    }
    done = subprocess.run(
        [shutil.which("bash"), "-c", PRELUDE + _block("bootstrap record")],
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return json.loads((tmp_path / "results/colab-bootstrap.json").read_text(encoding="utf-8"))


def test_the_record_carries_the_uv_found_the_pin_and_the_warning(tmp_path) -> None:
    record = _record(
        tmp_path,
        FOUND_UV="9.9.9",
        PINNED_UV=PIN,
        UV_WARNED="true",
        UV_WARNINGS=json.dumps([WARNING]),
    )
    assert record["uv_version"] == "9.9.9"
    assert record["uv_pinned"] == PIN
    assert record["uv_build_bound_warning"] is True
    assert record["uv_build_bound_warnings"] == [WARNING]


def _warning(tmp_path: Path, sync: str | None, portable: str | None) -> str:
    sync_log, portable_log = tmp_path / "sync.log", tmp_path / "portable.log"
    if sync is not None:
        sync_log.write_text(sync, encoding="utf-8")
    if portable is not None:
        portable_log.write_text(portable, encoding="utf-8")
    block = _block("uv warning").replace("SYNC_LOG=/tmp/zihin-sync.log", f"SYNC_LOG={sync_log}")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "python3").symlink_to(sys.executable)
    done = subprocess.run(
        [
            shutil.which("bash"),
            "-c",
            PRELUDE
            + f"PORTABLE_LOG={portable_log}\n"
            + block
            + 'printf "%s\\n%s\\n" "$UV_WARNED" "$UV_WARNINGS"\n',
        ],
        env={"PATH": f"{bin_dir}:{os.environ['PATH']}"},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return done.stdout


def test_the_warning_is_read_from_the_sync_log(tmp_path) -> None:
    out = _warning(tmp_path, f"Building zihin\n{WARNING}\nBuilt zihin\n", "")
    assert out.splitlines()[-2:] == ["true", json.dumps([WARNING])]


def test_the_warning_is_read_from_the_mirror_path_output(tmp_path) -> None:
    out = _warning(tmp_path, None, f"upstream refused\n{WARNING}\n")
    assert out.splitlines()[-2:] == ["true", json.dumps([WARNING])]


def test_no_warning_is_recorded_as_false(tmp_path) -> None:
    out = _warning(tmp_path, "Resolved 114 packages\n", "portable bootstrap done\n")
    assert out.splitlines()[-2:] == ["false", "[]"]


def test_the_sync_log_read_is_the_one_the_portable_bootstrap_writes() -> None:
    assert "SYNC_LOG=/tmp/zihin-sync.log" in _block("uv warning")
    assert "SYNC_LOG=/tmp/zihin-sync.log" in PORTABLE.read_text(encoding="utf-8")
