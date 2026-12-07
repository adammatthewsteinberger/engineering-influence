# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Reads the melody a model wrote for a song."""

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.note import Note
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.services.interfaces.json_object_reader_interface import (
    JsonObjectReaderInterface,
)
from engineering_influence.services.interfaces.melody_parser_interface import (
    MelodyParserInterface,
)


class MelodyParser(MelodyParserInterface):
    """The reply holds one JSON object:
    ``{"notes": [{"pitch": "E4", "start": 0, "beats": 1.5, "syllable": 0}]}``.

    ``start`` and ``beats`` count quarter notes from the start of the song. ``syllable`` is the number of the lyric
    syllable the note sings, counting from 0 through the whole song, or null for a note that holds the one before."""

    def __init__(self, reader: JsonObjectReaderInterface) -> None:
        """Use the reader that finds the JSON."""
        self._reader = reader

    def parse(self, text: str) -> tuple[Note, ...]:
        """The notes in the text, in the order written."""
        try:
            data = self._reader.read(text)
        except ValueError as error:
            raise self._refuse(str(error)) from error
        items = data.get("notes")
        if not isinstance(items, list) or not items:
            raise self._refuse("the melody has no notes")
        return tuple(self._note(number, item) for number, item in enumerate(items, 1))

    def _note(self, number: int, item: object) -> Note:
        if not isinstance(item, dict):
            raise self._refuse(f"note {number} is not an object")
        try:
            return Note(
                Pitch.parse(item.get("pitch")),  # type: ignore[arg-type]
                self._ticks(item.get("start"), "start"),
                Duration(self._ticks(item.get("beats"), "beats")),
                item.get("syllable"),
            )
        except (ValueError, OverflowError) as error:
            raise self._refuse(f"note {number}: {error}") from error

    @staticmethod
    def _ticks(beats: object, name: str) -> int:
        if isinstance(beats, int | float) and not isinstance(beats, bool):
            return round(beats * Duration.PPQ)
        raise ValueError(f"{name} is a number of beats")

    @staticmethod
    def _refuse(reason: str) -> ApplicationError:
        return ApplicationError(
            code="MELODY_UNPARSEABLE",
            message=f"the melody cannot be read: {reason}",
            http_status=422,
        )
