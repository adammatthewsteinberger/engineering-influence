# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).

"""PronunciationFile: the author's respellings come from one TOML table, and a bad file is named."""

from pathlib import Path

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.narration.pronunciation_file import PronunciationFile


def test_the_table_is_the_respellings(tmp_path: Path) -> None:
    path = tmp_path / "say.toml"
    path.write_text('[pronunciations]\nKokoro = "ko ko ro"\n', encoding="utf-8")
    assert PronunciationFile(path).load() == {"Kokoro": "ko ko ro"}


def test_a_file_with_no_table_has_no_respellings(tmp_path: Path) -> None:
    path = tmp_path / "say.toml"
    path.write_text("title = 'x'\n", encoding="utf-8")
    assert PronunciationFile(path).load() == {}


@pytest.mark.parametrize(
    "body", ["[pronunciations]\nKokoro = 3\n", "pronunciations = 'x'\n", "[pronunciations\n"]
)
def test_a_file_that_is_not_usable_is_named(tmp_path: Path, body: str) -> None:
    path = tmp_path / "say.toml"
    path.write_text(body, encoding="utf-8")
    with pytest.raises(ApplicationError) as error:
        PronunciationFile(path).load()
    assert error.value.code == "PRONUNCIATIONS_INVALID" and str(path) in error.value.message


def test_a_file_that_is_missing_is_named(tmp_path: Path) -> None:
    with pytest.raises(ApplicationError) as error:
        PronunciationFile(tmp_path / "nope.toml").load()
    assert error.value.code == "PRONUNCIATIONS_INVALID"
