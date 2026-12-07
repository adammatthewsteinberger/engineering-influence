# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: rendering a MIDI file to sound."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.rendered_audio import RenderedAudio


class AccompanimentRendererInterface(ABC):
    """One MIDI file per call. An adapter runs a synthesizer; the domain never does."""

    __slots__ = ()

    @abstractmethod
    def locate(self) -> str:
        """The path of the synthesizer, or an ApplicationError coded RENDERER_NOT_FOUND saying what to install or set.

        It checks everything a render needs (the program and its sound bank), so a missing one is found before a run is paid for.
        """

    @abstractmethod
    def render(self, midi: bytes) -> RenderedAudio:
        """The file played as a WAV. A render the synthesizer fails is returned with its status and log tail, not raised."""
