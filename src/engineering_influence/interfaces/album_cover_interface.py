# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: painting an album's cover."""

from __future__ import annotations

from abc import ABC, abstractmethod


class AlbumCoverInterface(ABC):
    """Paints the square cover a distributor asks for from an album's title and its own words."""

    __slots__ = ()

    @abstractmethod
    def paint(self, title: str, palette: tuple[str, ...], seed: str) -> bytes:
        """A 3000 by 3000 pixel RGB JPEG that carries the title. The same title, palette and seed give the same bytes."""
