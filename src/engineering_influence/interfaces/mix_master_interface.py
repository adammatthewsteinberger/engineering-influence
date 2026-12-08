# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: mixing the parts of a song into one recording, and mastering that recording."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from engineering_influence.models.music.mix_stem import MixStem
    from engineering_influence.models.music.rendered_audio import RenderedAudio


class MixMasterInterface(ABC):
    """Sums stems and sets a recording's level for streaming. An adapter runs an audio program."""

    __slots__ = ()

    @abstractmethod
    def locate(self) -> str:
        """The path of the audio program, or an ApplicationError coded MASTERING_NOT_CONFIGURED saying how to install it."""

    @abstractmethod
    def mix(self, stems: Sequence[MixStem], seconds: float) -> RenderedAudio:
        """The stems summed at their gains and cut to ``seconds``, as a floating-point stereo WAV that may pass full scale, or the failure."""

    @abstractmethod
    def master(self, wav: bytes, gain_db: float, true_peak_limit: float) -> RenderedAudio:
        """The recording raised by ``gain_db`` and limited so that no true peak passes ``true_peak_limit`` dBTP, as a 24-bit 44.1 kHz stereo WAV, or the failure."""
