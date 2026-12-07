# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: where genre profiles come from."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.genre_profile import GenreProfile


class GenreProfileLibraryInterface(ABC):
    """Holds the genre profiles that ship with the package and any the user adds."""

    __slots__ = ()

    @abstractmethod
    def names(self) -> tuple[str, ...]:
        """The names of every profile, sorted."""

    @abstractmethod
    def get(self, name: str) -> GenreProfile:
        """The profile with this name. Raise an ApplicationError coded GENRE_UNKNOWN when there is none."""
