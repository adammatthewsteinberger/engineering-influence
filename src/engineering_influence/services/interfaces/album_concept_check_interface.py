# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for AlbumConceptCheck."""

from abc import ABC, abstractmethod


class AlbumConceptCheckInterface(ABC):
    """Checks the album concept a model wrote."""

    __slots__ = ()

    @abstractmethod
    def problems(self, text: str) -> tuple[str, ...]:
        """Every problem with the concept, empty when it is usable."""
