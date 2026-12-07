# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for ReleasePapers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence


class ReleasePapersInterface(ABC):
    """The three documents that travel with a release: what a distributor is told, what the listener is told, and what was made."""

    __slots__ = ()

    @abstractmethod
    def metadata(
        self, title: str, genre: str, explicit: bool, songs: Sequence[tuple[int, str, float, str]]
    ) -> dict[str, Any]:
        """The album's and each song's details, from the songs' number, title, length in seconds and voice. Identifiers nobody has issued are null."""

    @abstractmethod
    def disclosure(
        self, version: str, voices: Sequence[tuple[int, str]], credits: Sequence[str]
    ) -> dict[str, Any]:
        """What was made by a program: the words, the music, the voice and the cover, with the voices and the credits their licences ask for."""

    @abstractmethod
    def manifest(
        self,
        version: str,
        tools: Mapping[str, str],
        files: Mapping[str, str],
        qc: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Everything the release is made of, with the digests of the files, the tools' versions and the checks' records."""
