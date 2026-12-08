# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Says which beats of a bar are strong, and when an early note still lands on one."""

from collections.abc import Set as AbstractSet
from typing import ClassVar

from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.interfaces.metric_grid_interface import MetricGridInterface


class MetricGrid(MetricGridInterface):
    """A beat is the pulse the denominator counts, except in a compound meter (6/8, 9/8, 12/8), where it is three eighths.
    Beat one is strong, and so is every other beat after it in a bar of an even number of beats (beats 1 and 3 of 4/4).
    A note a subdivision before a beat, with no note struck on that beat, anticipates it and takes its weight."""

    STRONG: ClassVar[int] = 2
    BEAT: ClassVar[int] = 1
    OFF: ClassVar[int] = 0
    COMPOUND_FROM: ClassVar[int] = 6

    def weight(self, time: TimeSignature, tick: int) -> int:
        """2 on a strong beat, 1 on a weak beat and 0 off the beat, for a tick counted from the start of the song."""
        within = tick % time.ticks_per_bar
        pulse = self._pulse(time)
        if within % pulse:
            return self.OFF
        index = within // pulse
        even = (time.ticks_per_bar // pulse) % 2 == 0
        return self.STRONG if index == 0 or (even and index % 2 == 0) else self.BEAT

    def felt(self, time: TimeSignature, tick: int, struck: AbstractSet[int]) -> tuple[int, int]:
        """The tick a note is heard on and its weight there. ``struck`` holds every tick a note starts on."""
        here = self.weight(time, tick)
        if here:
            return tick, here
        ahead = tick + self._pulse(time) // (3 if self._compound(time) else 2)
        weight = self.weight(time, ahead)
        if weight and ahead not in struck:
            return ahead, weight
        return tick, self.OFF

    def _compound(self, time: TimeSignature) -> bool:
        return (
            time.denominator == 8
            and time.numerator >= self.COMPOUND_FROM
            and time.numerator % 3 == 0
        )

    def _pulse(self, time: TimeSignature) -> int:
        if self._compound(time):
            return 3 * Duration.PPQ // 2
        return 4 * Duration.PPQ // time.denominator
