# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: packs a run's narrated audio into the files an audiobook store takes."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from engineering_influence.models.audiobook_part import AudiobookPart
    from engineering_influence.models.book_run import BookRun


class AudiobookPackagerInterface(ABC):
    """Makes the per-chapter MP3s, the retail sample and the chaptered M4B from the narrated chapters."""

    __slots__ = ()

    @abstractmethod
    def problem(self) -> str | None:
        """Why the files cannot be made on this machine, with the exact fix, or None when they can."""

    @abstractmethod
    async def package(
        self,
        run: BookRun,
        title: str,
        author: str,
        parts: Sequence[AudiobookPart],
        sample: str | None,
        cover: str | None,
        complete: bool,
    ) -> dict[str, Any]:
        """Store the packaged files and return a record of what was made, or why not. Never raises for an encoder."""
