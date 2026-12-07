# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for Arranger."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.arrangement import Arrangement
    from engineering_influence.models.music.genre_profile import GenreProfile
    from engineering_influence.models.music.score import Score


class ArrangerInterface(ABC):
    """Writes the band's parts for a song."""

    __slots__ = ()

    @abstractmethod
    def arrange(self, score: Score, profile: GenreProfile, seed: int) -> Arrangement:
        """The parts a genre's band plays under the score, the same for one score, genre and seed."""
