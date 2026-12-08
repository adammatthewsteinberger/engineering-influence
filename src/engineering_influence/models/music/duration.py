# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A length of time in a score, counted in ticks."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar

from engineering_influence.models.music.interfaces.duration_interface import DurationInterface

if TYPE_CHECKING:
    from engineering_influence.models.music.tempo import Tempo


@dataclass(frozen=True, slots=True)
class Duration(DurationInterface):
    """A positive number of ticks, where a quarter note is ``PPQ`` (480) ticks."""

    PPQ: ClassVar[int] = 480

    ticks: int

    def __post_init__(self) -> None:
        """Refuse a length that is not positive."""
        if not isinstance(self.ticks, int) or isinstance(self.ticks, bool) or self.ticks <= 0:
            raise ValueError("a duration is a positive number of ticks")

    @property
    def beats(self) -> float:
        """The length in quarter notes."""
        return self.ticks / self.PPQ

    def seconds(self, tempo: "Tempo") -> float:
        """The length in seconds at ``tempo``."""
        return tempo.seconds(self.ticks)
