# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Checks the length and the pacing of a song."""

from typing import ClassVar

from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.services.interfaces.form_checker_interface import FormCheckerInterface


class FormChecker(FormCheckerInterface):
    """A song under 1:30 or over 6:00 blocks. The rest warn, against the pop defaults: a length outside 2:30 to 3:30,
    a first chorus that starts outside 0:30 to 0:50, and a first note after 5 seconds. The limits move to the genre
    profiles in M6."""

    STAGE: ClassVar[str] = "form"
    MIN_SECONDS: ClassVar[float] = 90.0
    MAX_SECONDS: ClassVar[float] = 360.0
    BAND: ClassVar[tuple[float, float]] = (150.0, 210.0)
    FIRST_CHORUS: ClassVar[tuple[float, float]] = (30.0, 50.0)
    MAX_ENTRY: ClassVar[float] = 5.0

    def check(self, score: Score) -> tuple[QualityIssue, ...]:
        """The issues in the score."""
        found: list[QualityIssue] = []
        seconds = score.seconds
        if seconds < self.MIN_SECONDS:
            found.append(
                self._issue(
                    "FORM_TOO_SHORT",
                    f"the song runs {self._clock(seconds)}; a release needs 1:30",
                    True,
                )
            )
        elif seconds > self.MAX_SECONDS:
            found.append(
                self._issue(
                    "FORM_TOO_LONG",
                    f"the song runs {self._clock(seconds)}; a release stops at 6:00",
                    True,
                )
            )
        elif not self.BAND[0] <= seconds <= self.BAND[1]:
            found.append(
                self._issue(
                    "FORM_LENGTH",
                    f"the song runs {self._clock(seconds)}; pop runs 2:30 to 3:30",
                    False,
                )
            )
        chorus = [span for span in score.section_spans() if span[0] is SectionLabel.CHORUS]
        if chorus:
            arrives = score.tempo.seconds(chorus[0][1])
            if not self.FIRST_CHORUS[0] <= arrives <= self.FIRST_CHORUS[1]:
                found.append(
                    self._issue(
                        "FORM_FIRST_CHORUS",
                        f"the first chorus arrives at {self._clock(arrives)}; it belongs between 0:30 and 0:50",
                        False,
                    )
                )
        entry = score.tempo.seconds(score.notes[0].start_tick)
        if entry > self.MAX_ENTRY:
            found.append(
                self._issue(
                    "FORM_LATE_ENTRY",
                    f"the voice enters at {self._clock(entry)}; it should enter within 5 seconds",
                    False,
                )
            )
        return tuple(found)

    @staticmethod
    def _clock(seconds: float) -> str:
        whole = round(seconds)
        return f"{whole // 60}:{whole % 60:02d}"

    def _issue(self, code: str, detail: str, blocking: bool) -> QualityIssue:
        return QualityIssue(self.STAGE, code, detail, blocking)
