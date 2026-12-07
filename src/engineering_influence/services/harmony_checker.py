# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Checks that the melody and the chords agree."""

from typing import ClassVar

from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.services.interfaces.harmony_checker_interface import (
    HarmonyCheckerInterface,
)
from engineering_influence.services.interfaces.metric_grid_interface import MetricGridInterface


class HarmonyChecker(HarmonyCheckerInterface):
    """Every check warns, because an unparseable chord was already refused by the harmony parser. A melody should sit
    on chord tones on strong beats (at least 60% of them), a chorus should end on the tonic, and the chords
    should stay in the key apart from at most two borrowed ones.

    Cadences against punctuation are left for later: the lyric model keeps no punctuation. The limits move to the
    genre profiles in M6."""

    STAGE: ClassVar[str] = "harmony"
    MIN_CHORD_TONE_SHARE: ClassVar[float] = 0.6
    MIN_STRONG_NOTES: ClassVar[int] = 4
    MAX_BORROWED: ClassVar[int] = 2
    TONES: ClassVar[dict[str, tuple[int, ...]]] = {
        "": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11),
        "m7": (0, 3, 7, 10), "dim": (0, 3, 6), "dim7": (0, 3, 6, 9), "aug": (0, 4, 8),
        "sus2": (0, 2, 7), "sus4": (0, 5, 7), "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9),
        "9": (0, 4, 7, 10, 2), "m9": (0, 3, 7, 10, 2), "maj9": (0, 4, 7, 11, 2),
        "add9": (0, 4, 7, 2), "m7b5": (0, 3, 6, 10), "5": (0, 7),
    }  # fmt: skip
    MAJOR: ClassVar[frozenset[int]] = frozenset({0, 2, 4, 5, 7, 9, 11})
    MINOR: ClassVar[frozenset[int]] = frozenset({0, 2, 3, 5, 7, 8, 10, 11})

    def __init__(self, metric: MetricGridInterface) -> None:
        """Use the metric grid."""
        self._metric = metric

    def check(self, score: Score) -> tuple[QualityIssue, ...]:
        """The issues in the score."""
        tonic = self._pitch_class(score.key.tonic)
        found = self._tones(score) + self._chorus_ends(score, tonic)
        scale = self.MINOR if score.key.mode == "minor" else self.MAJOR
        borrowed = sorted(
            {
                span.chord.text
                for span in score.harmony.chords
                if (self._pitch_class(span.chord.root) - tonic) % 12 not in scale
            }
        )
        if len(borrowed) > self.MAX_BORROWED:
            found.append(
                self._issue(
                    "HARMONY_BORROWED",
                    f"{len(borrowed)} chords leave the key of {score.key.tonic} {score.key.mode}: "
                    f"{', '.join(borrowed)}",
                )
            )
        return tuple(found)

    def _tones(self, score: Score) -> list[QualityIssue]:
        struck = frozenset(n.start_tick for n in score.notes if n.syllable_index is not None)
        strong = 0
        agree = 0
        for note in score.notes:
            anchor, weight = self._metric.felt(score.time, note.start_tick, struck)
            chord = score.chord_at(anchor)
            if weight != 2 or chord is None:
                continue
            strong += 1
            root = self._pitch_class(chord.root)
            tones = {(root + step) % 12 for step in self.TONES[chord.quality]}
            if chord.bass:
                tones.add(self._pitch_class(chord.bass))
            agree += note.pitch.midi % 12 in tones
        if strong < self.MIN_STRONG_NOTES or agree / strong >= self.MIN_CHORD_TONE_SHARE:
            return []
        return [
            self._issue(
                "HARMONY_CHORD_TONES",
                f"only {agree} of {strong} notes on strong beats are tones of the chord under them",
            )
        ]

    def _chorus_ends(self, score: Score, tonic: int) -> list[QualityIssue]:
        away = 0
        for label, start, end in score.section_spans():
            sung = [n for n in score.notes if start <= n.start_tick < end]
            if label is SectionLabel.CHORUS and sung and sung[-1].pitch.midi % 12 != tonic:
                away += 1
        if not away:
            return []
        return [
            self._issue(
                "HARMONY_CHORUS_END",
                f"{away} chorus(es) end on a note other than the tonic {score.key.tonic}",
            )
        ]

    @staticmethod
    def _pitch_class(name: str) -> int:
        return Pitch.parse(f"{name}4").midi % 12

    def _issue(self, code: str, detail: str) -> QualityIssue:
        return QualityIssue(self.STAGE, code, detail, False)
