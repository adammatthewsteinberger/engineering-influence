# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Classifies a pair of rhyme keys."""

from typing import ClassVar

from engineering_influence.models.music.rhyme_key import RhymeKey
from engineering_influence.models.music.rhyme_type import RhymeType
from engineering_influence.services.interfaces.rhyme_classifier_interface import (
    RhymeClassifierInterface,
)


class RhymeClassifier(RhymeClassifierInterface):
    """Perfect rhyme: same vowel and tail, different onset. Family: same vowel, and every tail phone matches or sits in
    the same family of sounds (stops ``p/t/k``, fricatives ``s/z/f``, nasals ``m/n/ng``). Additive and subtractive: the second tail adds, or drops, final
    phones (``pain``/``paint``). Assonance: same vowel only. Consonance: same tail, different vowel. This is
    Pattison's order, strongest first. Rules decide; no model judges a rhyme."""

    FAMILIES: ClassVar[tuple[frozenset[str], ...]] = (
        frozenset({"P", "B", "T", "D", "K", "G"}),
        frozenset({"F", "V", "TH", "DH", "S", "Z", "SH", "ZH", "HH"}),
        frozenset({"CH", "JH"}),
        frozenset({"M", "N", "NG"}),
    )

    REDUCED: ClassVar[frozenset[str]] = frozenset({"AH", "IH", "IY", "ER"})
    STRENGTH: ClassVar[tuple[RhymeType, ...]] = (
        RhymeType.PERFECT,
        RhymeType.IDENTICAL,
        RhymeType.FAMILY,
        RhymeType.ADDITIVE,
        RhymeType.SUBTRACTIVE,
        RhymeType.ASSONANCE,
        RhymeType.CONSONANCE,
        RhymeType.NONE,
    )

    def best(self, firsts: tuple[RhymeKey, ...], seconds: tuple[RhymeKey, ...]) -> RhymeType:
        """The strongest relation over every pairing of the two words' pronunciations."""
        found = {self.classify(a, b) for a in firsts for b in seconds}
        return min(found, key=self.STRENGTH.index, default=RhymeType.NONE)

    def classify(self, first: RhymeKey, second: RhymeKey) -> RhymeType:
        """What the two keys share. Reduced vowels after the stress (``AH``, ``IH``, ``IY``, ``ER``) count as the same
        sound, so ``beautiful`` rhymes with ``dutiful``."""
        if first == second:
            return RhymeType.IDENTICAL
        a, b = self._tail(first), self._tail(second)
        if first.vowel != second.vowel:
            return RhymeType.CONSONANCE if a and a == b else RhymeType.NONE
        if a == b:
            return RhymeType.PERFECT
        if self._same_family(a, b):
            return RhymeType.FAMILY
        if len(b) > len(a) and b[: len(a)] == a:
            return RhymeType.ADDITIVE
        if len(a) > len(b) and a[: len(b)] == b:
            return RhymeType.SUBTRACTIVE
        return RhymeType.ASSONANCE

    def _tail(self, key: RhymeKey) -> tuple[str, ...]:
        return tuple("AH" if phone in self.REDUCED else phone for phone in key.tail)

    def _same_family(self, first: tuple[str, ...], second: tuple[str, ...]) -> bool:
        return len(first) == len(second) and all(
            a == b or any(a in family and b in family for family in self.FAMILIES)
            for a, b in zip(first, second, strict=True)
        )
