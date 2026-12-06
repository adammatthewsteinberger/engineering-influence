# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for RhymeKeyFinder."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.rhyme_key import RhymeKey


class RhymeKeyFinderInterface(ABC):
    """Finds the sounds a word offers a rhyme."""

    __slots__ = ()

    @abstractmethod
    def find(self, word: str) -> RhymeKey | None:
        """The word's rhyme key, or None when the dictionary does not know the word."""

    @abstractmethod
    def find_all(self, word: str) -> tuple[RhymeKey, ...]:
        """A key for each distinct pronunciation of the word that has a vowel; empty when the dictionary lacks it."""
