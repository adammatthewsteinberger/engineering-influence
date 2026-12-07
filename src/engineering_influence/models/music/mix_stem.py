# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""One part of a song, as a WAV, and how loud it sits in the mix."""

from dataclasses import dataclass
from math import isfinite
from typing import ClassVar

from engineering_influence.models.music.interfaces.mix_stem_interface import MixStemInterface


@dataclass(frozen=True, slots=True)
class MixStem(MixStemInterface):
    """``part`` names the stem (``vocal``, ``drums``, ``bass``...), ``wav`` is the file and ``gain_db`` the change to apply."""

    MIN_GAIN: ClassVar[float] = -60.0
    MAX_GAIN: ClassVar[float] = 24.0

    part: str
    wav: bytes
    gain_db: float

    def __post_init__(self) -> None:
        """Refuse an unnamed or empty stem, or a gain that is not a sane number of decibels."""
        if not isinstance(self.part, str) or not self.part.strip() or not self.wav:
            raise ValueError("a mix stem has a name and sound")
        if (
            isinstance(self.gain_db, bool)
            or not isinstance(self.gain_db, int | float)
            or not isfinite(self.gain_db)
            or not self.MIN_GAIN <= self.gain_db <= self.MAX_GAIN
        ):
            raise ValueError(f"a mix stem's gain is from {self.MIN_GAIN} to {self.MAX_GAIN} dB")
