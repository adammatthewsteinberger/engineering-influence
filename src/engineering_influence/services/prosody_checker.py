# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Checks that the melody puts the stress of the words on the strong beats."""

from collections.abc import Sequence
from statistics import mean
from typing import ClassVar

from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.note import Note
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.services.interfaces.metric_grid_interface import MetricGridInterface
from engineering_influence.services.interfaces.prosody_checker_interface import (
    ProsodyCheckerInterface,
)


class ProsodyChecker(ProsodyCheckerInterface):
    """Two checks block: a rest in the middle of a word, and two or more stressed syllables inside words that land on
    a weaker beat than an unstressed neighbour (when they are over a quarter of the contrasting pairs in words). The rest warn:
    the same stress inversion across words, content words on too few strong beats, long notes on unstressed syllables,
    lines with no breath, and phrase-final notes that are not much longer than the rest.

    A note one subdivision before a beat that nobody strikes counts as on that beat. A syllable's beat is the beat of
    the first note that sings it. The limits are the spec's where it gives one and a judgment where it does not."""

    STAGE: ClassVar[str] = "prosody"
    MAX_INVERTED_SHARE: ClassVar[float] = 0.25
    MIN_INVERSIONS_TO_BLOCK: ClassVar[int] = 2
    MISMATCH_SHARE: ClassVar[float] = 0.4
    MIN_MISMATCHES: ClassVar[int] = 3
    MIN_CONTENT_SHARE: ClassVar[float] = 0.6
    MIN_STRONG_SYLLABLES: ClassVar[int] = 4
    LONG_NOTE: ClassVar[int] = 2 * Duration.PPQ
    BREATH: ClassVar[int] = Duration.PPQ // 4
    MIN_LINE_ENDS: ClassVar[int] = 4
    MAX_BREATHLESS_SHARE: ClassVar[float] = 0.5
    FINAL_RATIO: ClassVar[float] = 2.5

    def __init__(self, metric: MetricGridInterface) -> None:
        """Use the metric grid."""
        self._metric = metric

    def check(self, score: Score) -> tuple[QualityIssue, ...]:
        """The issues in the score, blocking ones first within each check."""
        groups = score.groups()
        struck = frozenset(n.start_tick for n in score.notes if n.syllable_index is not None)
        weights = [self._metric.felt(score.time, g[0].start_tick, struck)[1] for g in groups]
        found: list[QualityIssue] = []
        found += self._rests(score, groups)
        found += self._stress(score, groups, weights)
        found += self._content(score, weights)
        found += self._long_weak(score, groups)
        found += self._breath(score, groups)
        found += self._final_ratio(score, groups)
        return tuple(found)

    def _rests(self, score: Score, groups: Sequence[tuple[Note, ...]]) -> list[QualityIssue]:
        gaps = [
            i
            for i in range(len(groups) - 1)
            if not score.syllables[i + 1].starts_word
            and groups[i + 1][0].start_tick > groups[i][-1].end_tick
        ]
        if not gaps:
            return []
        first = gaps[0]
        word = f"{score.syllables[first].text}-{score.syllables[first + 1].text}"
        where = self._bar(score, groups[first][-1].end_tick)
        return [
            self._issue(
                "PROSODY_REST_IN_WORD",
                f"{len(gaps)} rest(s) fall inside a word, first in {word!r} in bar {where}",
                True,
            )
        ]

    def _stress(
        self, score: Score, groups: Sequence[tuple[Note, ...]], weights: list[int]
    ) -> list[QualityIssue]:
        inside: list[int] = []
        across: list[int] = []
        inverted_inside: list[int] = []
        inverted_across: list[int] = []
        for i in range(len(score.syllables) - 1):
            a, b = score.syllables[i], score.syllables[i + 1]
            if a.ends_line or self._stressed(a) == self._stressed(b):
                continue
            wrong = (
                weights[i] < weights[i + 1] if self._stressed(a) else weights[i + 1] < weights[i]
            )
            (inside if not b.starts_word else across).append(i)
            if wrong:
                (inverted_inside if not b.starts_word else inverted_across).append(i)
        found: list[QualityIssue] = []
        if inverted_inside:
            first = inverted_inside[0]
            word = f"{score.syllables[first].text}-{score.syllables[first + 1].text}"
            blocking = (
                len(inverted_inside) >= self.MIN_INVERSIONS_TO_BLOCK
                and len(inverted_inside) / len(inside) > self.MAX_INVERTED_SHARE
            )
            found.append(
                self._issue(
                    "PROSODY_STRESS_INVERSION",
                    f"{len(inverted_inside)} of {len(inside)} stressed and unstressed syllable pairs inside words "
                    f"sit on the wrong beats, first in {word!r} in bar {self._bar(score, groups[first][0].start_tick)}",
                    blocking,
                )
            )
        if (
            len(inverted_across) >= self.MIN_MISMATCHES
            and len(inverted_across) / len(across) > self.MISMATCH_SHARE
        ):
            first = inverted_across[0]
            found.append(
                self._issue(
                    "PROSODY_STRESS_MISMATCH",
                    f"{len(inverted_across)} of {len(across)} stressed and unstressed syllable pairs sit on the wrong "
                    f"beats, first at {score.syllables[first].text!r} in bar "
                    f"{self._bar(score, groups[first][0].start_tick)}",
                    False,
                )
            )
        return found

    def _content(self, score: Score, weights: list[int]) -> list[QualityIssue]:
        strong = [s for s, weight in zip(score.syllables, weights, strict=True) if weight == 2]
        if len(strong) < self.MIN_STRONG_SYLLABLES:
            return []
        share = sum(not s.function_word for s in strong) / len(strong)
        if share >= self.MIN_CONTENT_SHARE:
            return []
        return [
            self._issue(
                "PROSODY_CONTENT_ON_BEAT",
                f"only {share:.0%} of the syllables on strong beats belong to content words; "
                f"songs put them there about {self.MIN_CONTENT_SHARE:.0%} of the time or more",
                False,
            )
        ]

    def _long_weak(self, score: Score, groups: Sequence[tuple[Note, ...]]) -> list[QualityIssue]:
        held = [
            g[0]
            for s, g in zip(score.syllables, groups, strict=True)
            if s.stress == 0
            and not s.ends_line
            and sum(n.duration.ticks for n in g) >= self.LONG_NOTE
        ]
        if not held:
            return []
        return [
            self._issue(
                "PROSODY_LONG_WEAK_NOTE",
                f"{len(held)} syllable(s) of two beats or more sit on unstressed syllables, first in bar "
                f"{self._bar(score, held[0].start_tick)}",
                False,
            )
        ]

    def _breath(self, score: Score, groups: Sequence[tuple[Note, ...]]) -> list[QualityIssue]:
        ends = [i for i, s in enumerate(score.syllables[:-1]) if s.ends_line]
        if len(ends) < self.MIN_LINE_ENDS:
            return []
        breathless = sum(
            groups[i + 1][0].start_tick - groups[i][-1].end_tick < self.BREATH for i in ends
        )
        if breathless / len(ends) <= self.MAX_BREATHLESS_SHARE:
            return []
        return [
            self._issue(
                "PROSODY_NO_BREATH",
                f"{breathless} of {len(ends)} lines run into the next with no rest to breathe in",
                False,
            )
        ]

    def _final_ratio(self, score: Score, groups: Sequence[tuple[Note, ...]]) -> list[QualityIssue]:
        finals: list[int] = []
        middles: list[int] = []
        for syllable, group in zip(score.syllables, groups, strict=True):
            (finals if syllable.ends_line else middles).append(
                sum(note.duration.ticks for note in group)
            )
        if len(finals) < 2 or not middles:
            return []
        ratio = mean(finals) / mean(middles)
        if ratio >= self.FINAL_RATIO:
            return []
        return [
            self._issue(
                "PROSODY_PHRASE_FINAL_SHORT",
                f"line-final notes are {ratio:.1f} times the length of the others; phrase ends are usually held "
                f"about {self.FINAL_RATIO} times as long",
                False,
            )
        ]

    @staticmethod
    def _stressed(syllable: Syllable) -> bool:
        return syllable.stress > 0

    @staticmethod
    def _bar(score: Score, tick: int) -> int:
        return tick // score.time.ticks_per_bar + 1

    def _issue(self, code: str, detail: str, blocking: bool) -> QualityIssue:
        return QualityIssue(self.STAGE, code, detail, blocking)
