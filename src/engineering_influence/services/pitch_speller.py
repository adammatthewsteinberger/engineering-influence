# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Spells a pitch with the sharps or flats its key uses."""

from typing import ClassVar

from engineering_influence.models.music.key_signature import KeySignature
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.services.interfaces.pitch_speller_interface import PitchSpellerInterface


class PitchSpeller(PitchSpellerInterface):
    """A key with flats in its signature writes the black keys as flats (``Bb``), every other key as sharps (``A#``)."""

    SHARPS: ClassVar[tuple[tuple[str, int], ...]] = (
        ("C", 0), ("C", 1), ("D", 0), ("D", 1), ("E", 0), ("F", 0),
        ("F", 1), ("G", 0), ("G", 1), ("A", 0), ("A", 1), ("B", 0),
    )  # fmt: skip
    FLATS: ClassVar[tuple[tuple[str, int], ...]] = (
        ("C", 0), ("D", -1), ("D", 0), ("E", -1), ("E", 0), ("F", 0),
        ("G", -1), ("G", 0), ("A", -1), ("A", 0), ("B", -1), ("B", 0),
    )  # fmt: skip

    def spell(self, pitch: Pitch, key: KeySignature) -> tuple[str, int, int]:
        """The letter, the alteration (-1, 0 or 1) and the octave, where middle C is ``("C", 0, 4)``."""
        table = self.FLATS if key.sharps < 0 else self.SHARPS
        step, alter = table[pitch.midi % 12]
        return step, alter, pitch.midi // 12 - 1
