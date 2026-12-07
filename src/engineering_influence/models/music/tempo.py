# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A tempo in beats (quarter notes) per minute."""

from dataclasses import dataclass

from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.interfaces.tempo_interface import TempoInterface


@dataclass(frozen=True, slots=True)
class Tempo(TempoInterface):
    """How fast a song goes, from 30 to 300 quarter notes a minute."""

    bpm: int

    def __post_init__(self) -> None:
        """Refuse a tempo no song is written at."""
        if not isinstance(self.bpm, int) or isinstance(self.bpm, bool) or not 30 <= self.bpm <= 300:
            raise ValueError("a tempo is from 30 to 300 beats per minute")

    def seconds(self, ticks: int) -> float:
        """How long ``ticks`` last at this tempo."""
        return ticks / Duration.PPQ * 60 / self.bpm
