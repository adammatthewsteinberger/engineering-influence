# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The singing corpora a voice may be trained from, read from the catalog that ships with the package."""

import tomllib
from importlib import resources
from typing import Any

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.training_corpora_interface import TrainingCorporaInterface
from engineering_influence.models.music.training_corpus import TrainingCorpus


class TomlTrainingCorpora(TrainingCorporaInterface):
    """``corpora.toml`` holds ``[[corpus]]`` tables. A table that is missing a key, has one the model does not know or is
    not usable stops the load with the reason: a catalog that is half read would hide a corpus."""

    KEYS = (
        "id", "name", "source_url", "terms_url", "download", "licence", "commercial_ok", "credit", "languages",
        "hours", "retrieved", "notes",
    )  # fmt: skip

    def __init__(self, text: str | None = None) -> None:
        """Read `text`, or the file shipped inside the wheel when none is given."""
        self._text = text
        self._found: tuple[TrainingCorpus, ...] | None = None

    def corpora(self) -> tuple[TrainingCorpus, ...]:
        """Every corpus, sorted by id."""
        if self._found is None:
            try:
                tables = tomllib.loads(self._text if self._text is not None else self._packaged())[
                    "corpus"
                ]
            except (tomllib.TOMLDecodeError, KeyError) as error:
                raise self._invalid(f"cannot be read ({error!r})") from error
            if not isinstance(tables, list) or any(not isinstance(t, dict) for t in tables):
                raise self._invalid("cannot be read (each corpus is a [[corpus]] table)")
            self._found = tuple(sorted((self._corpus(t) for t in tables), key=lambda c: c.id))
        return self._found

    def _corpus(self, table: dict[str, Any]) -> TrainingCorpus:
        keys = sorted(set(self.KEYS) ^ set(table))
        if keys:
            raise self._invalid(f"a table has missing or unknown key(s): {', '.join(keys)}")
        try:
            return TrainingCorpus(
                **{
                    **table,
                    "download": self._tuple(table["download"]),
                    "languages": self._tuple(table["languages"]),
                    "notes": self._tuple(table["notes"]),
                }
            )
        except (AttributeError, TypeError, ValueError) as error:
            raise self._invalid(str(error)) from error

    @staticmethod
    def _tuple(value: Any) -> Any:
        """A list from the file as a tuple; anything else is passed on as it is, so the model refuses it."""
        return tuple(value) if isinstance(value, list) else value

    @staticmethod
    def _invalid(reason: str) -> ApplicationError:
        return ApplicationError(
            code="VOICEBANK_INVALID",
            message=f"the training corpora are not usable: {reason}",
            http_status=400,
        )

    @staticmethod
    def _packaged() -> str:
        return (
            resources.files("engineering_influence.infrastructure.voice_bank")
            .joinpath("corpora.toml")
            .read_text(encoding="utf-8")
        )
