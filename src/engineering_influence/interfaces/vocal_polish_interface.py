# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: re-rendering a sung guide take for polish."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.rendered_audio import RenderedAudio


class VocalPolishInterface(ABC):
    """One song per call. An adapter runs a song-generation engine; the domain never does."""

    __slots__ = ()

    @abstractmethod
    def locate(self) -> str:
        """The path of the engine's program, or an ApplicationError coded VOCAL_TOOL_NOT_FOUND saying what to set."""

    @abstractmethod
    def polish(self, guide: bytes, lyrics: str, style: str, seed: int) -> RenderedAudio:
        """The guide re-rendered as a WAV, from its words and a short description of the style. A render the engine fails is
        returned with its status and log tail, not raised."""
