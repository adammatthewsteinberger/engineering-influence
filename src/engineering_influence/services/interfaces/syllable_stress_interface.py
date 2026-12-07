# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for SyllableStress."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.word_stress import WordStress


class SyllableStressInterface(ABC):
    """Says how many syllables a word has and which are stressed."""

    __slots__ = ()

    @abstractmethod
    def of(self, word: str) -> WordStress:
        """The stress pattern of the word, estimated from its spelling when the dictionary does not know it."""
