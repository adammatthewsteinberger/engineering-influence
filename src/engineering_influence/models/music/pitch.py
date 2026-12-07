# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A pitch as a MIDI note number, with the names a score uses."""

import re
from dataclasses import dataclass
from typing import ClassVar

from engineering_influence.models.music.interfaces.pitch_interface import PitchInterface


@dataclass(frozen=True, slots=True)
class Pitch(PitchInterface):
    """One note of the 128 MIDI notes, where middle C (``C4``) is 60 and ``C-1`` is 0."""

    NAMES: ClassVar[tuple[str, ...]] = (
        "C",
        "C#",
        "D",
        "D#",
        "E",
        "F",
        "F#",
        "G",
        "G#",
        "A",
        "A#",
        "B",
    )
    LETTERS: ClassVar[dict[str, int]] = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    ACCIDENTALS: ClassVar[dict[str, int]] = {"": 0, "#": 1, "b": -1}
    TEXT: ClassVar[re.Pattern[str]] = re.compile(r"([A-Ga-g])([#b]?)(-1|[0-9])")

    midi: int

    def __post_init__(self) -> None:
        """Refuse a note number outside the MIDI range."""
        if (
            not isinstance(self.midi, int)
            or isinstance(self.midi, bool)
            or not 0 <= self.midi <= 127
        ):
            raise ValueError("a pitch is a MIDI note number from 0 to 127")

    @classmethod
    def parse(cls, text: str) -> "Pitch":
        """Read a name such as ``C4``, ``F#3`` or ``Bb2``; sharps and flats are both understood."""
        found = cls.TEXT.fullmatch(text) if isinstance(text, str) else None
        if found is None:
            raise ValueError(
                f"not a pitch name: {text!r}; write a letter, an optional # or b, and an octave, as in C#4"
            )
        letter, accidental, octave = found.groups()
        number = (int(octave) + 1) * 12 + cls.LETTERS[letter.upper()] + cls.ACCIDENTALS[accidental]
        try:
            return cls(number)
        except ValueError as error:
            raise ValueError(f"pitch {text!r} is outside the MIDI range") from error

    @property
    def name(self) -> str:
        """The name with sharps, such as ``C#4``."""
        return f"{self.NAMES[self.midi % 12]}{self.midi // 12 - 1}"

    def semitones_to(self, other: "Pitch") -> int:
        """The signed distance up (positive) or down (negative) to ``other``."""
        return other.midi - self.midi
