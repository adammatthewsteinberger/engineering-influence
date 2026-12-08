# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: how a word is pronounced."""

from abc import ABC, abstractmethod


class PronunciationsInterface(ABC):
    """Looks up the pronunciations of English words. The domain never reads the dictionary itself."""

    __slots__ = ()

    @abstractmethod
    def lookup(self, word: str) -> tuple[tuple[str, ...], ...]:
        """Every pronunciation of the word as ARPAbet phones with stress digits on the vowels, in dictionary order.
        Case and surrounding space do not matter. An unknown word gives an empty tuple."""
