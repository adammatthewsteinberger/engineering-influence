# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Sets the rhythm of a sung section from the stress of its syllables, so a model only has to choose the pitches."""

from itertools import pairwise
from typing import ClassVar

from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.interfaces.metric_grid_interface import MetricGridInterface
from engineering_influence.services.interfaces.syllable_rhythm_interface import (
    SyllableRhythmInterface,
)


class SyllableRhythm(SyllableRhythmInterface):
    """A small model put stressed syllables on weak beats inside words more often than the prosody check allows
    (13 of 19 pairs in one gpt-oss:20b song), so the rhythm is set here and the model is asked only for pitches.

    Each line of words is given an even share of the section's bars (lines share bars when there are more lines than
    bars). Inside its share a line is set on a grid of eighths, or of sixteenths when it is too crowded for eighths: a
    syllable lasts until the next one starts, so no rest falls inside a line, and the line's last syllable holds until
    a breath before the line's share ends. Of the ways to place the syllables on the grid, the one taken puts stressed
    syllables on the strongest beats and unstressed ones on the weakest, spaced as evenly as it can while leaving the
    last syllable about three times as long as the others (a line should end on a long note), and never hears
    the stressed syllable of a word on a weaker beat than an unstressed neighbour in the same word.

    The beats are weighed as the prosody check hears them (``MetricGrid.felt``): a syllable just before a beat with
    nothing struck on that beat is heard on it. So a syllable that would be heard early is always followed by one on
    that beat, and a line never ends on one; every syllable is then heard where it starts. A line too crowded even
    for sixteenths is spaced evenly across its share and left for the checks to report."""

    UNITS: ClassVar[tuple[int, ...]] = (Duration.PPQ // 2, Duration.PPQ // 4)
    BREATH: ClassVar[int] = Duration.PPQ // 2
    STRESSED_GAIN: ClassVar[float] = 2.0
    UNSTRESSED_COST: ClassVar[float] = 1.0
    EVEN_COST: ClassVar[float] = 0.5
    LATE_COST: ClassVar[float] = 0.25
    FINAL_SHARE: ClassVar[int] = 2

    def __init__(self, metric: MetricGridInterface) -> None:
        """Weigh the beats with `metric`, as the prosody check does."""
        self._metric = metric

    def set(
        self, syllables: tuple[Syllable, ...], time: TimeSignature, ticks: int
    ) -> tuple[tuple[int, int], ...]:
        """One ``(start, length)`` in ticks for each syllable, in order, counted from the start of the section."""
        lines = self._lines(syllables)
        slots: list[tuple[int, int]] = []
        for line, (begin, end) in zip(lines, self._shares(len(lines), time, ticks), strict=True):
            slots += self._line(line, begin, end, time)
        return tuple(slots)

    @staticmethod
    def _lines(syllables: tuple[Syllable, ...]) -> list[list[Syllable]]:
        lines: list[list[Syllable]] = [[]]
        for syllable in syllables:
            lines[-1].append(syllable)
            if syllable.ends_line:
                lines.append([])
        return [line for line in lines if line]

    @staticmethod
    def _shares(count: int, time: TimeSignature, ticks: int) -> list[tuple[int, int]]:
        """Where each line's share of the section begins and ends: whole bars when there are enough, else beats."""
        bar = time.ticks_per_bar
        if ticks % bar == 0 and ticks // bar >= count:
            base, extra = divmod(ticks // bar, count)
            bounds = [0]
            for index in range(count):
                bounds.append(bounds[-1] + (base + (index < extra)) * bar)
        else:
            step = Duration.PPQ if ticks >= count * Duration.PPQ else 1
            bounds = [round(index * ticks / count / step) * step for index in range(count + 1)]
        return list(pairwise(bounds))

    def _line(
        self, line: list[Syllable], begin: int, end: int, time: TimeSignature
    ) -> list[tuple[int, int]]:
        for unit in self.UNITS:
            starts = self._placed(line, begin, end - self.BREATH, unit, time)
            if starts is not None:
                return self._slots(starts, end - self.BREATH)
        step = (end - begin) // len(line)
        return self._slots([begin + index * step for index in range(len(line))], end)

    def _placed(
        self, line: list[Syllable], begin: int, stop: int, unit: int, time: TimeSignature
    ) -> list[int] | None:
        """The best starts on a grid of `unit` from `begin`, each syllable ending by `stop`, or None when none fit."""
        grid = list(range(begin, stop - unit + 1, unit))
        if len(grid) < len(line):
            return None
        ideal = (stop - begin) / (len(line) + self.FINAL_SHARE)
        weights = [self._metric.weight(time, tick) for tick in grid]
        early = [self._heard_on(time, tick) for tick in grid]
        last = len(line) - 1
        best: list[list[float | None]] = [[None] * len(grid) for _ in line]
        back: list[list[int]] = [[-1] * len(grid) for _ in line]
        for j, tick in enumerate(grid):
            if last == 0 and early[j] is not None:
                continue
            best[0][j] = self._gain(line[0], weights[j]) - self.LATE_COST * (tick - begin) / unit
        for i in range(1, len(line)):
            for k in range(i, len(grid)):
                if i == last and early[k] is not None:
                    continue
                for j in range(i - 1, k):
                    before = best[i - 1][j]
                    if before is None or not self._may_follow(line, i, grid, j, k, weights, early):
                        continue
                    spacing = abs(grid[k] - grid[j] - ideal) / unit
                    score = before + self._gain(line[i], weights[k]) - self.EVEN_COST * spacing
                    current = best[i][k]
                    if current is None or score > current:
                        best[i][k], back[i][k] = score, j
        ends = [(score, k) for k, score in enumerate(best[last]) if score is not None]
        if not ends:
            return None
        k = max(ends, key=lambda end: (end[0], -end[1]))[1]
        chosen = [k]
        for i in range(last, 0, -1):
            k = back[i][k]
            chosen.append(k)
        return [grid[k] for k in reversed(chosen)]

    def _may_follow(
        self,
        line: list[Syllable],
        i: int,
        grid: list[int],
        j: int,
        k: int,
        weights: list[int],
        early: list[int | None],
    ) -> bool:
        """Whether syllable `i` may start at grid[k] after syllable i-1 at grid[j]."""
        if early[j] is not None and grid[k] != early[j]:
            return False
        before, after = line[i - 1], line[i]
        if after.starts_word or (before.stress > 0) == (after.stress > 0):
            return True
        stressed, other = (weights[j], weights[k]) if before.stress else (weights[k], weights[j])
        return stressed >= other

    def _heard_on(self, time: TimeSignature, tick: int) -> int | None:
        """The beat a syllable starting at `tick` is heard on when nothing is struck on it, or None if it is heard
        where it starts."""
        heard, _ = self._metric.felt(time, tick, frozenset())
        return heard if heard != tick else None

    def _gain(self, syllable: Syllable, weight: int) -> float:
        return self.STRESSED_GAIN * weight if syllable.stress else -self.UNSTRESSED_COST * weight

    @staticmethod
    def _slots(starts: list[int], stop: int) -> list[tuple[int, int]]:
        return [
            (start, end - start) for start, end in zip(starts, [*starts[1:], stop], strict=True)
        ]
