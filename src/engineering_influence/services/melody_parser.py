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

    def pitches(self, text: str) -> tuple[Pitch, ...]:
        """The pitches of ``{"pitches": [..]}`` in order, one for each syllable of a section whose rhythm is set."""
        try:
            data = self._reader.read(text)
        except ValueError as error:
            raise self._refuse(str(error)) from error
        items = data.get("pitches")
        if not isinstance(items, list) or not items:
            raise self._refuse("the melody has no pitches")
        return tuple(self._pitch(number, item) for number, item in enumerate(items, 1))

    def _pitch(self, number: int, item: object) -> Pitch:
        if not isinstance(item, str):
            raise self._refuse(f"pitch {number} is not a pitch name")
        try:
            return Pitch.parse(str(self._spelled(item)))
        except ValueError as error:
            raise self._refuse(f"pitch {number}: {error}") from error

    def _note(self, number: int, item: object) -> Note:
        if not isinstance(item, dict):
            raise self._refuse(f"note {number} is not an object")
        try:
            start = self._beats(item.get("start"), "start")
            length = self._beats(item.get("beats"), "beats")
            first = round(start * Duration.PPQ)
            return Note(
                Pitch.parse(self._spelled(item.get("pitch"))),  # type: ignore[arg-type]
                first,
                # round the end, not the length, so notes that touch in beats touch in ticks
                Duration(round((start + length) * Duration.PPQ) - first),
                item.get("syllable"),
            )
        except (ValueError, OverflowError) as error:
            raise self._refuse(f"note {number}: {error}") from error

    @staticmethod
    def _beats(beats: object, name: str) -> float:
        if isinstance(beats, int | float) and not isinstance(beats, bool):
            return float(beats)
        raise ValueError(f"{name} is a number of beats")

    @staticmethod
    def _spelled(pitch: object) -> object:
        """A pitch name with flat and sharp signs as b and #; anything else as given, for the reader to refuse."""
        return pitch.replace("♭", "b").replace("♯", "#") if isinstance(pitch, str) else pitch

    @staticmethod
    def _refuse(reason: str) -> ApplicationError:
        return ApplicationError(
            code="MELODY_UNPARSEABLE",
            message=f"the melody cannot be read: {reason}",
            http_status=422,
        )
