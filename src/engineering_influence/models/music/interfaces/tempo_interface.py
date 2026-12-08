# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for Tempo."""

from abc import ABC, abstractmethod


class TempoInterface(ABC):
    """A tempo in beats (quarter notes) per minute."""

    __slots__ = ()

    @abstractmethod
    def seconds(self, ticks: int) -> float:
        """How long ``ticks`` last at this tempo."""
