# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for TimeSignature."""

from abc import ABC, abstractmethod


class TimeSignatureInterface(ABC):
    """A time signature such as 4/4 or 6/8."""

    __slots__ = ()

    @property
    @abstractmethod
    def ticks_per_bar(self) -> int:
        """The length of a bar in ticks."""
