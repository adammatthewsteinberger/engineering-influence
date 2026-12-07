# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The gate a polished vocal must pass to replace the guide: the notes, the words and the voice."""

import re
from math import log2, sqrt
from statistics import median
from typing import ClassVar

from engineering_influence.models.music.score import Score
from engineering_influence.models.music.vocal_measure import VocalMeasure
from engineering_influence.models.music.vocal_verdict import VocalVerdict
from engineering_influence.services.interfaces.vocal_gate_interface import VocalGateInterface


class VocalGate(VocalGateInterface):
    """A take passes when at least 85% of the score's notes are sung within 50 cents (a note's pitch is the median of the
    pitched frames in the middle 60% of the note, so an onset or a scoop does not count against it, and a note with no pitched
    frame is a miss), the speech recogniser hears at most 15% of the lyric's words wrong (the edit distance over the words, with
    case and punctuation set aside), and the take's voice is within a cosine distance of 0.25 of the guide's. The limits are
    ADR 0021's for the first two; the third is a first guess that the spike's measurements are to settle."""

    MIN_WITHIN: ClassVar[float] = 0.85
    CENTS: ClassVar[float] = 50.0
    MAX_WORD_ERRORS: ClassVar[float] = 0.15
    MAX_DRIFT: ClassVar[float] = 0.25
    MIDDLE: ClassVar[tuple[float, float]] = (0.2, 0.8)
    WORD: ClassVar[re.Pattern[str]] = re.compile(r"[^a-z0-9']")

    def lyric(self, score: Score) -> str:
        """The words of the song as the singer is to say them: lower case, one space between words, no punctuation."""
        return " ".join(self._lyric(score))

    def judge(self, score: Score, guide: VocalMeasure, take: VocalMeasure) -> VocalVerdict:
        """The verdict on the take."""
        within = self._within(score, take)
        errors = self._word_errors(self._lyric(score), take.text)
        drift = self._drift(guide.voice, take.voice)
        reasons: list[str] = []
        if not within >= self.MIN_WITHIN:
            reasons.append(
                f"{within:.1%} of the notes are within {self.CENTS:.0f} cents, and {self.MIN_WITHIN:.0%} are needed"
            )
        if not errors <= self.MAX_WORD_ERRORS:
            reasons.append(
                f"{errors:.1%} of the words were heard wrong, and {self.MAX_WORD_ERRORS:.0%} is the most allowed"
            )
        if not drift <= self.MAX_DRIFT:
            reasons.append(
                f"the voice drifted {drift:.2f} from the guide's, and {self.MAX_DRIFT:.2f} is the most allowed"
            )
        return VocalVerdict(
            not reasons, round(within, 4), round(errors, 4), round(drift, 4), tuple(reasons)
        )

    def _within(self, score: Score, take: VocalMeasure) -> float:
        hits = 0
        for note in score.notes:
            span = score.tempo.seconds(note.duration.ticks)
            start = score.tempo.seconds(note.start_tick)
            low, high = self.MIDDLE
            heard = take.pitch.voiced(start + low * span, start + high * span)
            if heard:
                target = 440.0 * 2 ** ((note.pitch.midi - 69) / 12)
                hits += abs(1200 * log2(median(heard) / target)) <= self.CENTS
        return hits / len(score.notes)

    @classmethod
    def _lyric(cls, score: Score) -> list[str]:
        words: list[str] = []
        for syllable in score.syllables:
            if syllable.starts_word or not words:
                words.append("")
            words[-1] += syllable.text
        return [w for w in (cls.WORD.sub("", word.lower()) for word in words) if w]

    @classmethod
    def _word_errors(cls, wanted: list[str], heard: str) -> float:
        """The edit distance between the words wanted and the words heard, over the words wanted."""
        if not wanted:
            return 0.0
        got = [
            w
            for w in (
                cls.WORD.sub("", word.lower().replace("\u2019", "'")) for word in heard.split()
            )
            if w
        ]
        row = list(range(len(got) + 1))
        for i, word in enumerate(wanted, 1):
            row, last = [i], row
            for j, other in enumerate(got, 1):
                row.append(min(last[j] + 1, row[j - 1] + 1, last[j - 1] + (word != other)))
        return row[-1] / len(wanted)

    @staticmethod
    def _drift(guide: tuple[float, ...], take: tuple[float, ...]) -> float:
        """The cosine distance between two voices; 1 for voices that cannot be compared."""
        if len(guide) != len(take):
            return 1.0
        # scaled first, so that very large numbers cannot overflow into inf and nan
        big, bigger = max(abs(a) for a in guide), max(abs(b) for b in take)
        if not big or not bigger:
            return 1.0
        one, two = [a / big for a in guide], [b / bigger for b in take]
        reach = sqrt(sum(a * a for a in one)) * sqrt(sum(b * b for b in two))
        return 1.0 - sum(a * b for a, b in zip(one, two, strict=True)) / reach
