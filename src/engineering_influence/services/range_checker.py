# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Checks that the melody sits where the cast voice can sing it."""

from itertools import pairwise
from math import sqrt
from statistics import mean
from typing import ClassVar

from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.services.interfaces.range_checker_interface import (
    RangeCheckerInterface,
)


class RangeChecker(RangeCheckerInterface):
    """A note outside the voice's hard range blocks. The rest warn: a note outside the safe range, a tessitura (the
    duration-weighted mean pitch plus and minus one standard deviation) that leaves the safe range, a first chorus
    whose span is not 5 to 7 semitones, a mean interval above 4 semitones, and more than two leaps that carry the
    melody further from its centre (von Hippel and Huron).

    The safe range stands in for the comfort band until the voice bank adds passaggio and vowel data (M7), and the
    limits move to the genre profiles in M6."""

    STAGE: ClassVar[str] = "range"
    HOOK_LOW: ClassVar[int] = 5
    HOOK_HIGH: ClassVar[int] = 7
    MAX_MEAN_INTERVAL: ClassVar[float] = 4.0
    LEAP: ClassVar[int] = 5
    MAX_OUTWARD_LEAPS: ClassVar[int] = 2

    def check(self, score: Score, voice: VoiceProfile) -> tuple[QualityIssue, ...]:
        """The issues in the score for this voice."""
        found: list[QualityIssue] = []
        reach = [n for n in score.notes if not voice.contains_hard(n.pitch)]
        if reach:
            found.append(
                self._issue(
                    "RANGE_HARD",
                    f"{len(reach)} note(s) are outside what the {voice.part.value} voice can sing "
                    f"({voice.hard_low.name} to {voice.hard_high.name}), first {reach[0].pitch.name} in bar "
                    f"{reach[0].start_tick // score.time.ticks_per_bar + 1}",
                    True,
                )
            )
        high = [
            n
            for n in score.notes
            if voice.contains_hard(n.pitch) and not voice.contains_safe(n.pitch)
        ]
        if high:
            found.append(
                self._issue(
                    "RANGE_SAFE",
                    f"{len(high)} note(s) are outside the safe range ({voice.safe_low.name} to "
                    f"{voice.safe_high.name}), first {high[0].pitch.name} in bar "
                    f"{high[0].start_tick // score.time.ticks_per_bar + 1}",
                    False,
                )
            )
        pitches = [n.pitch.midi for n in score.notes]
        centre, spread = self._tessitura(score)
        if centre - spread < voice.safe_low.midi or centre + spread > voice.safe_high.midi:
            found.append(
                self._issue(
                    "RANGE_TESSITURA",
                    f"the melody lives around MIDI {centre:.1f} give or take {spread:.1f}, which leaves the safe "
                    f"range {voice.safe_low.midi} to {voice.safe_high.midi}",
                    False,
                )
            )
        found += self._hook(score)
        steps = [abs(b - a) for a, b in pairwise(pitches)]
        if steps and mean(steps) > self.MAX_MEAN_INTERVAL:
            found.append(
                self._issue(
                    "RANGE_MEAN_INTERVAL",
                    f"the average interval is {mean(steps):.1f} semitones; above {self.MAX_MEAN_INTERVAL:.0f} a "
                    "tune is hard to sing back",
                    False,
                )
            )
        outward = sum(
            abs(b - a) >= self.LEAP
            and abs(b - centre) > abs(a - centre)
            and abs(b - centre) > spread
            for a, b in pairwise(pitches)
        )
        if outward > self.MAX_OUTWARD_LEAPS:
            found.append(
                self._issue(
                    "RANGE_OUTWARD_LEAP",
                    f"{outward} leaps jump away from the centre of the melody to a far note; leaps usually turn back",
                    False,
                )
            )
        return tuple(found)

    @staticmethod
    def _tessitura(score: Score) -> tuple[float, float]:
        total = sum(n.duration.ticks for n in score.notes)
        centre = sum(n.pitch.midi * n.duration.ticks for n in score.notes) / total
        variance = sum(n.duration.ticks * (n.pitch.midi - centre) ** 2 for n in score.notes) / total
        return centre, sqrt(variance)

    def _hook(self, score: Score) -> list[QualityIssue]:
        spans = [s for s in score.section_spans() if s[0] is SectionLabel.CHORUS]
        if not spans:
            return []
        _, start, end = spans[0]
        sung = [n.pitch.midi for n in score.notes if start <= n.start_tick < end]
        if not sung or self.HOOK_LOW <= max(sung) - min(sung) <= self.HOOK_HIGH:
            return []
        return [
            self._issue(
                "RANGE_HOOK",
                f"the first chorus spans {max(sung) - min(sung)} semitones; a hook sits in "
                f"{self.HOOK_LOW} to {self.HOOK_HIGH}",
                False,
            )
        ]

    def _issue(self, code: str, detail: str, blocking: bool) -> QualityIssue:
        return QualityIssue(self.STAGE, code, detail, blocking)
