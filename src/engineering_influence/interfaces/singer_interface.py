# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: singing a score's words and notes."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.rendered_audio import RenderedAudio
    from engineering_influence.models.music.voice import Voice


class SingerInterface(ABC):
    """One song per call. An adapter runs a singing engine; the domain never does."""

    __slots__ = ()

    @abstractmethod
    def locate(self) -> str:
        """The path of the engine, or an ApplicationError coded SINGER_NOT_FOUND saying what to install or set.

        It checks everything a song needs but the voice (the engine and its checkout), so a missing one is found before a run is paid for.
        """

    @abstractmethod
    def require(self, voice: Voice) -> None:
        """Raise SINGER_NOT_FOUND unless the voice's models are installed, so a missing one is found before a song is paid for."""

    @abstractmethod
    def sing(self, script: str, voice: Voice) -> RenderedAudio:
        """The script (a ``.ds`` file's text) sung by the voice, as a WAV. A voice that is not installed raises
        SINGER_NOT_FOUND; a song the engine fails is returned with its status and log tail, not raised."""
