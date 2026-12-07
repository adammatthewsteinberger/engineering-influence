# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""What the checks measure of one recording: its pitch, the words heard in it and a fingerprint of the voice."""

from dataclasses import dataclass
from math import isfinite

from engineering_influence.models.music.interfaces.vocal_measure_interface import (
    VocalMeasureInterface,
)
from engineering_influence.models.music.pitch_track import PitchTrack


@dataclass(frozen=True, slots=True)
class VocalMeasure(VocalMeasureInterface):
    """``text`` is what a speech recogniser heard; ``voice`` is the speaker embedding, a vector of numbers whose length is the engine's."""

    pitch: PitchTrack
    text: str
    voice: tuple[float, ...]

    @staticmethod
    def _finite(value: float) -> bool:
        """Whether the number is finite; a whole number too big for a float is not."""
        try:
            return isfinite(value)
        except OverflowError:
            return False

    def __post_init__(self) -> None:
        """Refuse a pitch that is not a track, text that is not text, or a voice that is empty or not finite."""
        parts = ((self.pitch, PitchTrack), (self.text, str))
        if any(not isinstance(value, kind) for value, kind in parts):
            raise ValueError("a measure has a pitch track and the text heard")
        if (
            not isinstance(self.voice, tuple)
            or not self.voice
            or any(
                isinstance(v, bool) or not isinstance(v, int | float) or not self._finite(v)
                for v in self.voice
            )
        ):
            raise ValueError("a measure's voice is a non-empty tuple of finite numbers")
