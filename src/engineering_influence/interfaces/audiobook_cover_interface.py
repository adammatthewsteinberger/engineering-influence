# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port for the audiobook's square cover."""

from abc import ABC, abstractmethod


class AudiobookCoverInterface(ABC):
    """Turn a book's finished cover into the square cover an audiobook store asks for."""

    __slots__ = ()

    @abstractmethod
    def square(self, cover: bytes) -> bytes:
        """The square RGB JPEG for the cover image given as bytes; raise ApplicationError when the bytes are not an image."""
