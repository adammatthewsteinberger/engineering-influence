# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for ChordSpan."""

from abc import ABC, abstractmethod


class ChordSpanInterface(ABC):
    """A chord held for a stretch of the song."""

    __slots__ = ()

    @property
    @abstractmethod
    def end_tick(self) -> int:
        """The tick where the chord stops."""
