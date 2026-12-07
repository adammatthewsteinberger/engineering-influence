# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for TracklistCheck."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.album_spec import AlbumSpec
    from engineering_influence.models.music.genre_profile import GenreProfile
    from engineering_influence.models.music.tracklist import Tracklist


class TracklistCheckInterface(ABC):
    """Checks a tracklist against the brief and its genre."""

    __slots__ = ()

    @abstractmethod
    def problems(
        self, tracklist: Tracklist, album: AlbumSpec | None, profile: GenreProfile | None
    ) -> tuple[str, ...]:
        """Every broken rule, empty when the tracklist is usable."""
