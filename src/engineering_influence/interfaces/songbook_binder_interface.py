# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: binding song PDFs into one songbook."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence


class SongbookBinderInterface(ABC):
    """Joins finished PDFs. An adapter uses a PDF library; the domain never does."""

    __slots__ = ()

    @abstractmethod
    def bind(self, songs: Sequence[tuple[str, bytes]]) -> bytes:
        """One PDF with every song's pages in the order given, and an outline entry titled for each song."""
