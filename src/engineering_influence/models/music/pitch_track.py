# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The pitch of a recording measured at a steady step, with 0 where nothing is pitched."""

from dataclasses import dataclass
from math import ceil, isfinite
from typing import ClassVar

from engineering_influence.models.music.interfaces.pitch_track_interface import (
    PitchTrackInterface,
)


@dataclass(frozen=True, slots=True)
class PitchTrack(PitchTrackInterface):
    """``hertz[i]`` is the pitch ``i * step_seconds`` seconds in, or 0 for a frame with no pitch (a breath, a consonant, a rest)."""

    MIN_STEP: ClassVar[float] = 1e-6

    step_seconds: float
    hertz: tuple[float, ...]

    def __post_init__(self) -> None:
        """Refuse a step that is not a positive number, no frames, or a pitch that is negative or not finite."""
        if (
            isinstance(self.step_seconds, bool)
            or not isinstance(self.step_seconds, int | float)
            or not self._finite(self.step_seconds)
            or self.step_seconds < self.MIN_STEP
        ):
            raise ValueError("a pitch track's step is a number of seconds, at least a microsecond")
        if (
            not isinstance(self.hertz, tuple)
            or not self.hertz
            or any(
                isinstance(h, bool)
                or not isinstance(h, int | float)
                or not self._finite(h)
                or h < 0
                for h in self.hertz
            )
        ):
            raise ValueError("a pitch track is a non-empty tuple of pitches, each 0 or more")

    @staticmethod
    def _finite(value: float) -> bool:
        """Whether the number is finite; a whole number too big for a float is not."""
        try:
            return isfinite(value)
        except OverflowError:
            return False

    def voiced(self, start: float, end: float) -> tuple[float, ...]:
        """The pitches of the frames that start in ``[start, end)`` seconds and have one."""
        first = max(0, ceil(start / self.step_seconds))
        last = ceil(end / self.step_seconds)
        return tuple(h for h in self.hertz[first:last] if h > 0)
