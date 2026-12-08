# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The checks' verdict on a polished take."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.vocal_verdict_interface import (
    VocalVerdictInterface,
)


@dataclass(frozen=True, slots=True)
class VocalVerdict(VocalVerdictInterface):
    """``within_cents`` is the share of the score's notes sung within 50 cents, ``word_error_rate`` the words wrong out of the words
    in the lyric, and ``voice_drift`` the cosine distance between the take's voice and the guide's. ``reasons`` says what failed, and a take
    passes exactly when none did."""

    passed: bool
    within_cents: float
    word_error_rate: float
    voice_drift: float
    reasons: tuple[str, ...]

    def __post_init__(self) -> None:
        """A take passes exactly when no check failed."""
        if self.passed is not (not self.reasons):
            raise ValueError("a take passes exactly when no check failed")
