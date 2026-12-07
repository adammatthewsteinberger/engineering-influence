# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Writes a song's words and chords as text a model can set a tune to."""

from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.interfaces.score_assembler_interface import (
    ScoreAssemblerInterface,
)
from engineering_influence.services.interfaces.song_chart_interface import SongChartInterface


class SongChart(SongChartInterface):
    """The numbers are the ones the score assembler checks, so a model that follows the chart sings every syllable once.
    A stressed syllable, primary or secondary, is written in upper case (``[4]WA-[5]ter``) from the same stress the prosody check reads, so the
    model sees what the check will see."""

    def __init__(self, assembler: ScoreAssemblerInterface) -> None:
        """Use the assembler that gives each syllable its stress."""
        self._assembler = assembler

    def lyrics(self, sheet: LyricSheet) -> str:
        """The words, a line to a row, each syllable as ``[number]text``."""
        syllables = self._assembler.syllables(sheet)
        number = 0
        rows: list[str] = []
        for section in sheet.sections:
            rows.append(f"{section.label.value}:")
            for line in section.lines:
                words: list[str] = []
                for word in line.words:
                    parts: list[str] = []
                    for part in word.parts:
                        text = part.upper() if syllables[number].stress else part
                        parts.append(f"[{number}]{text}")
                        number += 1
                    words.append("-".join(parts))
                rows.append("  " + " ".join(words))
        return "\n".join(rows)

    def outline(self, sheet: LyricSheet) -> str:
        """``verse: 4 lines, 28 syllables`` for each section."""
        return "\n".join(
            f"{section.label.value}: {len(section.lines)} lines, "
            f"{sum(line.syllable_count for line in section.lines)} syllables"
            for section in sheet.sections
        )

    def harmony(self, harmony: Harmony, time: TimeSignature) -> str:
        """The bars of each section with their chords, and where each bar starts in beats (quarter notes)."""
        bar = time.ticks_per_bar
        beats = bar / Duration.PPQ
        chords: dict[int, list[str]] = {}
        for span in harmony.chords:
            chords.setdefault(span.start_tick // bar, []).append(span.chord.text)
        rows: list[str] = []
        done = 0
        for section in harmony.form:
            rows.append(f"{section.label.value}, bars {done + 1} to {done + section.bars}:")
            for index in range(done, done + section.bars):
                rows.append(
                    f"  bar {index + 1}, beat {index * beats:g}: {' | '.join(chords.get(index, []))}"
                )
            done += section.bars
        rows.append(
            f"{done} bars of {time.numerator}/{time.denominator}, {done * beats:g} beats in all"
        )
        return "\n".join(rows)
