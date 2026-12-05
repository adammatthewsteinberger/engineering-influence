# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Reads the author's respellings, the words a narrator gets wrong, from a TOML file."""

import tomllib
from pathlib import Path

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.narration.interfaces.pronunciation_file_interface import (
    PronunciationFileInterface,
)


class PronunciationFile(PronunciationFileInterface):
    """A TOML file with one table, ``[pronunciations]``, of ``word = "how to say it"`` pairs.

    ````toml
    [pronunciations]
    Kokoro = "ko ko ro"
    ````

    The file is the author's, kept outside any book, so one fix serves every book.
    """

    def __init__(self, path: Path) -> None:
        """Remember where the file is."""
        self._path = path

    def load(self) -> dict[str, str]:
        """The respellings, or an error that names the file and what is wrong with it."""
        try:
            data = tomllib.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as error:
            raise self._invalid(f"it cannot be read: {error}") from error
        table = data.get("pronunciations", {})
        if not isinstance(table, dict) or not all(
            isinstance(word, str) and isinstance(spoken, str) for word, spoken in table.items()
        ):
            raise self._invalid("[pronunciations] must map words to text")
        return dict(table)

    def _invalid(self, reason: str) -> ApplicationError:
        return ApplicationError(
            code="PRONUNCIATIONS_INVALID",
            message=f"the pronunciation file {self._path} is not usable: {reason}",
            http_status=400,
        )
