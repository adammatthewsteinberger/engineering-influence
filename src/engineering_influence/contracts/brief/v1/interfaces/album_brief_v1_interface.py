# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for AlbumBriefV1."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.album_spec import AlbumSpec


class AlbumBriefV1Interface(ABC):
    """Version 1 of the album settings inside a brief."""

    __slots__ = ()

    @abstractmethod
    def to_model(self) -> AlbumSpec:
        """The same settings as the pure model a brief is built from."""
