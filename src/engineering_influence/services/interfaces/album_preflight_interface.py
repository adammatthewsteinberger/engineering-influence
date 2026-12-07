# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for AlbumPreflight."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.book_brief import BookBrief


class AlbumPreflightInterface(ABC):
    """Refuses an album that cannot be made, before a run is saved and any money is spent."""

    __slots__ = ()

    @abstractmethod
    def check(self, brief: BookBrief, release: bool) -> None:
        """Raise an ApplicationError when the album's genre is unknown, no voice may sing it or LilyPond is missing."""
