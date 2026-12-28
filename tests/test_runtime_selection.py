"""Runtime selection lines must name every declared Colab runtime (K-231)."""

from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

REPOSITORY = pathlib.Path(__file__).resolve().parents[1]


def _colab_checker():
    path = REPOSITORY / "scripts/check_colab_notebook.py"
    spec = importlib.util.spec_from_file_location("check_colab_notebook", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_colab_notebook_rt"] = module
    spec.loader.exec_module(module)
    return module


def _conditions_checker():
    path = REPOSITORY / "scripts/check_declared_conditions.py"
    spec = importlib.util.spec_from_file_location("check_declared_conditions_rt", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_declared_conditions_rt"] = module
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("declared", "line", "ok"),
    [
        ("A100 ya da G4", "Çalışma zamanı → A100 GPU veya G4 GPU", True),
        ("A100 or G4", "Runtime -> A100 GPU or G4 GPU", True),
        ("A100 ya da G4", "Çalışma zamanı → A100 GPU", False),
        ("A100 ya da G4", "Çalışma zamanı → G4 GPU", False),
        ("A100 ya da G4", "Çalışma zamanı → A100 GPU, G4 GPU ve T4 GPU", False),
        ("A100", "Çalışma zamanı → A100 GPU", True),
    ],
)
def test_selection_line_matches_declared_set(declared, line, ok) -> None:
    nb = _colab_checker()
    want = nb.runtimes_in_text(declared)
    got = nb.runtimes_in_text(line)
    assert (got == want) is ok


def test_runtime_resolver_accepts_dual_declaration(tmp_path, monkeypatch) -> None:
    nb_path = tmp_path / "zihin-colab.ipynb"
    nb_path.write_text(
        '{"cells":[{"cell_type":"markdown","source":["Çalışma zamanı → A100 ve G4 GPU\\n"]}],'
        '"nbformat":4,"nbformat_minor":5}\n',
        encoding="utf-8",
    )
    readme = tmp_path / "README.md"
    readme.write_text("Çalışma zamanı → A100 GPU veya G4 GPU\n", encoding="utf-8")
    colab_checker = _colab_checker()
    cond_checker = _conditions_checker()
    monkeypatch.setattr(colab_checker, "NOTEBOOK", nb_path)
    monkeypatch.setattr(colab_checker, "ALSO_SELECTS", ())
    monkeypatch.setattr(colab_checker, "REPOSITORY", tmp_path)
    monkeypatch.setattr(
        cond_checker,
        "_load",
        lambda name: colab_checker,
    )
    monkeypatch.setattr(cond_checker, "REPOSITORY", tmp_path)
    got, _ = cond_checker._runtime("A100 ya da G4")
    assert got == "A100 ya da G4"
