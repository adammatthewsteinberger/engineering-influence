# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for Voice."""

from abc import ABC, abstractmethod


class VoiceInterface(ABC):
    """One castable voice."""

    __slots__ = ()

    @property
    @abstractmethod
    def id(self) -> str:
        """The voice as ``bank:mode``."""
