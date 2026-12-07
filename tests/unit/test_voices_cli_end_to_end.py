# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""`ei voices` through the real runtime: the shipped catalog, and an attestation written to the file the environment names."""

from pathlib import Path

import pytest

from engineering_influence.runtime.cli_runtime import CliRuntime


def test_the_shipped_catalog_is_listed_and_an_attestation_is_kept_in_the_named_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    kept = tmp_path / "attestations.toml"
    monkeypatch.setenv("EI_VOICES_ATTESTATIONS", str(kept))
    monkeypatch.setenv("EI_VOICE_CATALOGS", "")
    cli = CliRuntime().build()
    assert cli.run(["voices", "list"]) == 0
    assert "lem_ds25" in capsys.readouterr().out
    assert cli.run(["voices", "attest", "lem_ds25", "terms_review", "--by", "Ada"]) == 0
    assert 'bank_id = "lem_ds25"' in kept.read_text(encoding="utf-8")
    assert cli.run(["voices", "show", "lem_ds25"]) == 0
