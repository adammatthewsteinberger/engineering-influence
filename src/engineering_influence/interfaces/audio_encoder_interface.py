# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: turns WAV files into the formats audiobook stores take."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from pathlib import Path


class AudioEncoderInterface(ABC):
    """Encodes finished audio. The domain never runs an encoder: an adapter does."""

    __slots__ = ()

    @abstractmethod
    def problem(self) -> str | None:
        """Why this encoder cannot run, with the exact way to fix it, or None when it can."""

    @abstractmethod
    def mp3(
        self, sources: Sequence[Path], target: Path, tags: Mapping[str, str], cover: Path | None
    ) -> None:
        """One retail MP3 (44.1 kHz, 192 kbps, mono, levelled) from the WAV files joined in order."""

    @abstractmethod
    def m4b(
        self,
        sources: Sequence[Path],
        chapters: Sequence[tuple[str, float]],
        target: Path,
        tags: Mapping[str, str],
        cover: Path | None,
    ) -> None:
        """One chaptered M4B from the WAV files joined in order; ``chapters`` are (title, seconds) in the same order."""
