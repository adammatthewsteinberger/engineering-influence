# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Finds the rhyme key of a word."""

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.models.music.rhyme_key import RhymeKey
from engineering_influence.services.interfaces.rhyme_key_finder_interface import (
    RhymeKeyFinderInterface,
)


class RhymeKeyFinder(RhymeKeyFinderInterface):
    """The key starts at the last *primary*-stressed vowel. A secondary stress after it (``paybacks``) does not move the
    key; a word with no primary stress falls back to its last secondary-stressed vowel, then its last vowel. This is the
    fix for the `pronouncing` package, which starts at any stressed vowel."""

    def __init__(self, pronunciations: PronunciationsInterface) -> None:
        """Look words up in the given pronunciations."""
        self._pronunciations = pronunciations

    def find(self, word: str) -> RhymeKey | None:
        """The rhyme key from the word's first pronunciation that has a vowel, or None when there is none."""
        keys = self.find_all(word)
        return keys[0] if keys else None

    def find_all(self, word: str) -> tuple[RhymeKey, ...]:
        """One key for each distinct pronunciation that has a vowel, in dictionary order."""
        keys = [
            self._key(phones)
            for phones in self._pronunciations.lookup(word)
            if self._vowels(phones)
        ]
        return tuple(dict.fromkeys(keys))

    @staticmethod
    def _vowels(phones: tuple[str, ...]) -> list[int]:
        return [i for i, phone in enumerate(phones) if phone[-1].isdigit()]

    def _key(self, phones: tuple[str, ...]) -> RhymeKey:
        start = self._start(phones)
        onset: list[str] = []
        index = start - 1
        while index >= 0 and not phones[index][-1].isdigit():
            onset.insert(0, phones[index])
            index -= 1
        return RhymeKey(
            tuple(onset),
            phones[start].rstrip("012"),
            tuple(phone.rstrip("012") for phone in phones[start + 1 :]),
        )

    def _start(self, phones: tuple[str, ...]) -> int:
        for mark in ("1", "2"):
            marked = [i for i, phone in enumerate(phones) if phone.endswith(mark)]
            if marked:
                return marked[-1]
        return self._vowels(phones)[-1]
