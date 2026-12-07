# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for NotePiece."""

from abc import ABC, abstractmethod


class NotePieceInterface(ABC):
    """One written note or rest."""

    __slots__ = ()

    @property
    @abstractmethod
    def end_tick(self) -> int:
        """The tick where the piece ends."""
