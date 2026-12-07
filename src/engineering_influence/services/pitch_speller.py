# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Spells a pitch the way its key writes it."""

from typing import ClassVar

from engineering_influence.models.music.key_signature import KeySignature
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.services.interfaces.pitch_speller_interface import PitchSpellerInterface


class PitchSpeller(PitchSpellerInterface):
    """A note in the key's scale is spelled as the scale spells it, so a key with six flats writes ``Cb`` and a key with
    six sharps writes ``E#``. A minor key also spells its raised sixth and seventh degrees from the scale (``F#`` in G
    minor). Any other note is a chromatic one: sharps in a key with no flats, flats in a key with flats, and never
    ``E#``, ``B#``, ``Cb`` or ``Fb``."""

    LETTERS: ClassVar[str] = "CDEFGAB"
    NATURALS: ClassVar[tuple[int, ...]] = (0, 2, 4, 5, 7, 9, 11)
    SHARP_ORDER: ClassVar[str] = "FCGDAEB"
    FLAT_ORDER: ClassVar[str] = "BEADGCF"
    SHARPS: ClassVar[tuple[tuple[str, int], ...]] = (
        ("C", 0), ("C", 1), ("D", 0), ("D", 1), ("E", 0), ("F", 0),
        ("F", 1), ("G", 0), ("G", 1), ("A", 0), ("A", 1), ("B", 0),
    )  # fmt: skip
    FLATS: ClassVar[tuple[tuple[str, int], ...]] = (
        ("C", 0), ("D", -1), ("D", 0), ("E", -1), ("E", 0), ("F", 0),
        ("G", -1), ("G", 0), ("A", -1), ("A", 0), ("B", -1), ("B", 0),
    )  # fmt: skip

    def spell(self, pitch: Pitch, key: KeySignature) -> tuple[str, int, int]:
        """The letter, the alteration (-2 to 2) and the octave, where middle C is ``("C", 0, 4)``."""
        step, alter = self._scale(key).get(pitch.midi % 12) or self._chromatic(pitch, key)
        return step, alter, (pitch.midi - alter) // 12 - 1

    def _scale(self, key: KeySignature) -> dict[int, tuple[str, int]]:
        count = key.sharps
        order, shift = (self.SHARP_ORDER, 1) if count > 0 else (self.FLAT_ORDER, -1)
        marked = order[: abs(count)]
        signature = {letter: (shift if letter in marked else 0) for letter in self.LETTERS}
        spelled: dict[int, tuple[str, int]] = {}
        for letter, natural in zip(self.LETTERS, self.NATURALS, strict=True):
            spelled[(natural + signature[letter]) % 12] = (letter, signature[letter])
        if key.mode == "minor":
            tonic = self.LETTERS.index(key.tonic[0])
            for back in (1, 2):
                letter = self.LETTERS[(tonic - back) % 7]
                raised = (self.NATURALS[self.LETTERS.index(letter)] + signature[letter] + 1) % 12
                spelled.setdefault(raised, (letter, signature[letter] + 1))
        return spelled

    def _chromatic(self, pitch: Pitch, key: KeySignature) -> tuple[str, int]:
        return (self.FLATS if key.sharps < 0 else self.SHARPS)[pitch.midi % 12]
