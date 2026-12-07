# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for GenreProfileParser."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Mapping

    from engineering_influence.models.music.genre_profile import GenreProfile


class GenreProfileParserInterface(ABC):
    """Turns a TOML table into a genre profile."""

    __slots__ = ()

    @abstractmethod
    def parse(self, data: Mapping[str, Any]) -> GenreProfile:
        """The profile in the table. Raise ValueError when it is not a usable profile."""
