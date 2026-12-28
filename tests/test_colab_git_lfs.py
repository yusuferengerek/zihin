"""The Colab bootstrap installs git-lfs; the portable bootstrap only names it (K-212, S-86).

On 2026-11-23 the Colab image came without git-lfs, the portable bootstrap stopped
on it as designed, and the package was installed by hand in a scratch cell. The
Colab half now runs that install itself and prints the version. The block is run
here with a PATH that holds only git and a stand-in `apt-get`, so the absent, the
present and the failed install are each exercised without touching the machine.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
COLAB = REPOSITORY / "scripts/colab_bootstrap.sh"
PORTABLE = REPOSITORY / "scripts/bootstrap_repo.sh"
PRELUDE = "set -Eeuo pipefail\nfail() { printf 'FAILED: %s\\n' \"$*\" >&2; exit 1; }\n"
VERSION = "git-lfs/3.4.1 (stand-in)"


def _block() -> str:
    text = COLAB.read_text(encoding="utf-8")
    return text[text.index("# >>> git lfs") : text.index("# <<< git lfs")]


def _stand_in_lfs(path: Path) -> None:
    path.write_text(f'#!/bin/sh\necho "{VERSION}"\n', encoding="utf-8")
    path.chmod(0o755)


def _run(tmp_path: Path, script: str, *, present: bool, installs: bool):
    """Runs `script` with only git, a stand-in apt-get and maybe git-lfs on PATH."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "git").symlink_to(shutil.which("git"))
    ready = tmp_path / "git-lfs.ready"
    _stand_in_lfs(ready)
    if present:
        _stand_in_lfs(bin_dir / "git-lfs")
    log = tmp_path / "apt-get.log"
    body = f'#!/bin/sh\necho "$@" >> "{log}"\n'
    if installs:
        body += f'{shutil.which("cp")} "{ready}" "{bin_dir}/git-lfs"\n'
    else:
        body += 'echo "E: Unable to locate package git-lfs" >&2\nexit 100\n'
    (bin_dir / "apt-get").write_text(body, encoding="utf-8")
    (bin_dir / "apt-get").chmod(0o755)
    done = subprocess.run(
        [shutil.which("bash"), "-c", PRELUDE + script],
        env={"PATH": str(bin_dir), "HOME": str(tmp_path)},
        capture_output=True,
        text=True,
        timeout=60,
    )
    calls = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return done, calls


def test_the_colab_path_installs_git_lfs_when_it_is_absent(tmp_path) -> None:
    done, calls = _run(tmp_path, _block(), present=False, installs=True)
    assert done.returncode == 0, done.stderr
    assert calls == ["install -y -qq git-lfs"]
    assert f"git-lfs: {VERSION}" in done.stdout


def test_the_colab_path_leaves_an_installed_git_lfs_alone(tmp_path) -> None:
    done, calls = _run(tmp_path, _block(), present=True, installs=True)
    assert done.returncode == 0, done.stderr
    assert calls == []
    assert f"git-lfs: {VERSION}" in done.stdout


def test_the_colab_path_stops_when_the_install_fails(tmp_path) -> None:
    done, calls = _run(tmp_path, _block(), present=False, installs=False)
    assert done.returncode == 1
    assert calls == ["install -y -qq git-lfs"]
    assert "FAILED: apt-get could not install git-lfs" in done.stderr
    assert "git-lfs:" not in done.stdout


def test_the_install_runs_before_the_portable_bootstrap() -> None:
    text = COLAB.read_text(encoding="utf-8")
    assert text.index('step "C2. Git LFS"') < text.index('step "D. Portable bootstrap"')


def test_the_portable_path_still_stops_with_the_instruction(tmp_path) -> None:
    """A workstation installs system packages itself; the portable script never does."""
    text = PORTABLE.read_text(encoding="utf-8")
    commands = [line for line in text.splitlines() if not line.lstrip().startswith("#")]
    assert not [line for line in commands if re.match(r"\s*(sudo\s+)?apt(-get)?\s", line)]
    check = next(line for line in commands if line.startswith("command -v git-lfs"))
    done, calls = _run(tmp_path, check, present=False, installs=True)
    assert done.returncode == 1
    assert calls == []
    assert "git-lfs is not installed (apt-get install git-lfs)" in done.stderr
