# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for MixLevels."""

from __future__ import annotations

from abc import ABC, abstractmethod


class MixLevelsInterface(ABC):
    """How loud each part of a song sits against the others."""

    __slots__ = ()

    @abstractmethod
    def gain_db(self, part: str) -> float:
        """The change, in decibels, to apply to the named part: ``vocal``, ``drums``, ``bass`` or an instrument's name."""
