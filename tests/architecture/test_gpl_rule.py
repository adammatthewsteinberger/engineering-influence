"""The package is MIT: no GPL-licensed Python library may be imported anywhere in it (ADR 0020)."""

from pathlib import Path

from architecture_metrics import ArchitectureMetrics


def _count(tmp_path: Path, files: dict[str, str]) -> int:
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return ArchitectureMetrics(source=tmp_path).gpl_imports()


def test_import_of_a_banned_library_counts_once(tmp_path: Path) -> None:
    assert _count(tmp_path, {"services/a.py": "import cmudict\n"}) == 1


def test_from_import_and_submodule_and_alias_all_count(tmp_path: Path) -> None:
    text = "from cmudict import entries\nimport abjad.core\nimport pedalboard as p\n"
    assert _count(tmp_path, {"services/a.py": text}) == 3


def test_type_checking_guarded_import_still_counts(tmp_path: Path) -> None:
    text = "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    import cmudict\n"
    assert _count(tmp_path, {"services/a.py": text}) == 1


def test_lookalike_names_do_not_count(tmp_path: Path) -> None:
    text = (
        "import pronouncing_helpers\nimport ly_rics\nfrom engineering_influence.ly_rics import x\n"
    )
    assert _count(tmp_path, {"services/a.py": text}) == 0


def test_every_layer_is_checked(tmp_path: Path) -> None:
    files = {
        f"{layer}/a.py": "import mingus\n" for layer in ("models", "infrastructure", "runtime")
    }
    assert _count(tmp_path, files) == 3


def test_package_init_files_are_checked(tmp_path: Path) -> None:
    assert _count(tmp_path, {"services/__init__.py": "import cmudict\n"}) == 1


def test_script_folders_are_checked(tmp_path: Path) -> None:
    assert _count(tmp_path, {"migrations/x.py": "import pedalboard\n"}) == 1
