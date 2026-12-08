# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""What a look through a WAV file found, before any loudness is measured."""

from dataclasses import dataclass
from math import isfinite

from engineering_influence.models.music.interfaces.audio_facts_interface import AudioFactsInterface


@dataclass(frozen=True, slots=True)
class AudioFacts(AudioFactsInterface):
    """``peak`` is the loudest finite sample as a fraction of full scale (1.0 is 0 dBFS). ``clipped_samples`` counts the
    samples at or past full scale, ``longest_silence_seconds`` is the longest run quieter than -60 dBFS, and
    ``non_finite_samples`` counts NaN and infinite samples, which only a floating-point file can hold."""

    seconds: float
    sample_rate: int
    channels: int
    peak: float
    clipped_samples: int
    longest_silence_seconds: float
    non_finite_samples: int

    def __post_init__(self) -> None:
        """Refuse an impossible reading."""
        counts = (self.sample_rate, self.channels, self.clipped_samples, self.non_finite_samples)
        reals = (self.seconds, self.peak, self.longest_silence_seconds)
        if any(isinstance(n, bool) or not isinstance(n, int) for n in counts) or any(
            isinstance(r, bool) or not isinstance(r, int | float) or not isfinite(r) for r in reals
        ):
            raise ValueError("audio facts are whole counts and finite numbers")
        if (
            not self.seconds > 0
            or self.sample_rate < 1
            or self.channels < 1
            or min(
                self.peak,
                self.longest_silence_seconds,
                self.clipped_samples,
                self.non_finite_samples,
            )
            < 0
            or self.longest_silence_seconds > self.seconds
        ):
            raise ValueError(
                "audio facts: a positive length, rate and channels, and nothing negative"
            )
