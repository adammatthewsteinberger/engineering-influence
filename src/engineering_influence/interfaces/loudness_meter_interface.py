# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: measuring how loud a recording is."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.loudness_measurement import LoudnessMeasurement


class LoudnessMeterInterface(ABC):
    """Reads a WAV's integrated loudness, true peak and loudest short-term loudness."""

    __slots__ = ()

    @abstractmethod
    def measure(self, wav: bytes) -> LoudnessMeasurement:
        """What the WAV measures, or an ApplicationError coded STAGE_OUTPUT_INVALID when it cannot be measured (silence included)."""
