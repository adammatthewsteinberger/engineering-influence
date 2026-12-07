# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for WordPhonemes."""

from abc import ABC, abstractmethod


class WordPhonemesInterface(ABC):
    """Says how a word's phones fall across its sung syllables."""

    __slots__ = ()

    @abstractmethod
    def syllables(self, word: str, count: int) -> tuple[tuple[str, ...], ...]:
        """The ARPAbet phones of each of the ``count`` syllables. Raise ApplicationError SCORE_UNWRITABLE when the word is
        unknown or has no pronunciation with that many syllables."""
