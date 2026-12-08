# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for RhymeSchemeFinder."""

from abc import ABC, abstractmethod


class RhymeSchemeFinderInterface(ABC):
    """Letters a run of line endings by how they rhyme."""

    __slots__ = ()

    @abstractmethod
    def scheme(self, words: tuple[str, ...]) -> str:
        """One letter per word, the same letter for words that rhyme (``AABB``), and ``?`` for a word with no key."""
