# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A chord held for a stretch of the song."""

from dataclasses import dataclass

from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.interfaces.chord_span_interface import ChordSpanInterface


@dataclass(frozen=True, slots=True)
class ChordSpan(ChordSpanInterface):
    """A chord that sounds from ``start_tick`` for ``duration``."""

    chord: ChordSymbol
    start_tick: int
    duration: Duration

    def __post_init__(self) -> None:
        """Refuse a chord, start or length of the wrong kind."""
        if (
            not isinstance(self.chord, ChordSymbol)
            or not isinstance(self.duration, Duration)
            or not isinstance(self.start_tick, int)
            or isinstance(self.start_tick, bool)
            or self.start_tick < 0
        ):
            raise ValueError(
                "a chord span has a ChordSymbol and a Duration and starts at a whole number of ticks from 0"
            )

    @property
    def end_tick(self) -> int:
        """The tick where the chord stops."""
        return self.start_tick + self.duration.ticks
