# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A key: a tonic and a mode."""

from dataclasses import dataclass
from typing import ClassVar

from engineering_influence.models.music.interfaces.key_signature_interface import (
    KeySignatureInterface,
)


@dataclass(frozen=True, slots=True)
class KeySignature(KeySignatureInterface):
    """A tonic such as ``F#`` or ``Bb`` and a mode, ``major`` or ``minor``."""

    MAJOR: ClassVar[dict[str, int]] = {
        "Cb": -7, "Gb": -6, "Db": -5, "Ab": -4, "Eb": -3, "Bb": -2, "F": -1, "C": 0,
        "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": 7,
    }  # fmt: skip
    MODES: ClassVar[tuple[str, ...]] = ("major", "minor")

    tonic: str
    mode: str

    def __post_init__(self) -> None:
        """Refuse a key this model cannot place on the circle of fifths."""
        if self.mode not in self.MODES or self._major_tonic() not in self.MAJOR:
            raise ValueError(
                f"not a key: {self.tonic!r} {self.mode!r}; write a tonic such as Bb and major or minor"
            )

    @property
    def sharps(self) -> int:
        """Position on the circle of fifths: sharps in the signature, negative for flats."""
        return self.MAJOR[self._major_tonic()]

    def distance(self, other: "KeySignature") -> int:
        """How many fifths apart two keys are, the short way round the circle.

        A major key and its relative minor are 0 apart, and so are enharmonic keys such as C# and Db major."""
        apart = abs(self.sharps - other.sharps) % 12
        return min(apart, 12 - apart)

    def _major_tonic(self) -> str:
        """The tonic of the major key with this signature (a minor key's relative major, three semitones up)."""
        if self.mode != "minor":
            return self.tonic
        return self.MINOR_TO_MAJOR.get(self.tonic, "")

    MINOR_TO_MAJOR: ClassVar[dict[str, str]] = {
        "Ab": "Cb", "Eb": "Gb", "Bb": "Db", "F": "Ab", "C": "Eb", "G": "Bb", "D": "F", "A": "C",
        "E": "G", "B": "D", "F#": "A", "C#": "E", "G#": "B", "D#": "F#", "A#": "C#",
    }  # fmt: skip
