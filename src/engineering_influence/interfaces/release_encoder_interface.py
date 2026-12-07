# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: turning a master into the files a distributor takes."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping


class ReleaseEncoderInterface(ABC):
    """Encodes a 24-bit master as FLAC, as a dithered 16-bit WAV and as a short MP3 preview, each tagged."""

    __slots__ = ()

    @abstractmethod
    def locate(self) -> str:
        """The path of the audio program, or an ApplicationError coded MASTERING_NOT_CONFIGURED saying how to install it."""

    @abstractmethod
    def flac(self, wav: bytes, tags: Mapping[str, str]) -> bytes:
        """The master as FLAC at its own bit depth, or an ApplicationError coded STAGE_OUTPUT_INVALID quoting the tool's log."""

    @abstractmethod
    def wav16(self, wav: bytes) -> bytes:
        """The master as a 16-bit WAV, dithered, or an ApplicationError coded STAGE_OUTPUT_INVALID."""

    @abstractmethod
    def preview(self, wav: bytes, tags: Mapping[str, str]) -> bytes:
        """Thirty seconds of the master as an MP3, or an ApplicationError coded STAGE_OUTPUT_INVALID."""
