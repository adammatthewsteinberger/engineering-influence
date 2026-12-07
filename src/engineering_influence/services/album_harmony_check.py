# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Checks the chords of one song of an album against its plan, its words and the genre."""

from typing import ClassVar

from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.services.harmony_checker import HarmonyChecker
from engineering_influence.services.interfaces.album_harmony_check_interface import (
    AlbumHarmonyCheckInterface,
)
from engineering_influence.services.note_splitter import NoteSplitter


class AlbumHarmonyCheck(AlbumHarmonyCheckInterface):
    """Five rules, each blocking. The sections are the form the tracklist chose, in order, intro and outro included. The
    song runs the length the tracklist planned, give or take a fifth, and never under 1:30 or over 6:00. Every chord
    is a multiple of a 64th note long, so three chords to a 4/4 bar are refused (LilyPond cannot write them). The
    chords leave the key by no more than the genre allows. And a section has room for its words: at most three syllables
    to a beat.

    ``HarmonyChecker`` reads a finished score, so it cannot run here; the melody stage runs it."""

    LENGTH_TOLERANCE: ClassVar[float] = 0.2
    MIN_SECONDS: ClassVar[int] = 90
    MAX_SECONDS: ClassVar[int] = 360
    MAX_SYLLABLES_PER_BEAT: ClassVar[int] = 3
    UNSUNG: ClassVar[frozenset[SectionLabel]] = frozenset({SectionLabel.INTRO, SectionLabel.OUTRO})

    def problems(
        self, harmony: Harmony, sheet: LyricSheet, plan: SongPlan, profile: GenreProfile
    ) -> tuple[str, ...]:
        """The problems with the harmony, in the order the rules are listed."""
        found: list[str] = []
        form = profile.forms[plan.form]
        labels = tuple(section.label for section in harmony.form)
        right_form = labels == form
        if not right_form:
            found.append(
                f"the sections must be, in order: {', '.join(x.value for x in form)}; "
                f"the harmony has {', '.join(x.value for x in labels)}"
            )
        found += self._length(harmony, plan)
        found += self._grid(harmony, plan)
        found += self._borrowed(harmony, plan, profile)
        if right_form:
            found += self._room(harmony, sheet, plan)
        return tuple(found)

    def _length(self, harmony: Harmony, plan: SongPlan) -> list[str]:
        bars = sum(section.bars for section in harmony.form)
        seconds = plan.tempo.seconds(bars * plan.time.ticks_per_bar)
        low = max(float(self.MIN_SECONDS), plan.seconds * (1 - self.LENGTH_TOLERANCE))
        high = min(float(self.MAX_SECONDS), plan.seconds * (1 + self.LENGTH_TOLERANCE))
        if low <= seconds <= high:
            return []
        return [
            (
                f"the harmony is {bars} bars, which runs {seconds:.0f} seconds; the song should run between "
                f"{low:.0f} and {high:.0f} seconds, which is about {plan.bars} bars"
            )
        ]

    def _grid(self, harmony: Harmony, plan: SongPlan) -> list[str]:
        off = [
            span
            for span in harmony.chords
            if span.start_tick % NoteSplitter.GRID or span.duration.ticks % NoteSplitter.GRID
        ]
        if not off:
            return []
        bar = off[0].start_tick // plan.time.ticks_per_bar + 1
        return [
            (
                f"{len(off)} chord(s) do not fit the grid of a 64th note, first in bar {bar}; "
                f"share a {plan.meter} bar between one, two or four chords"
            )
        ]

    def _borrowed(self, harmony: Harmony, plan: SongPlan, profile: GenreProfile) -> list[str]:
        tonic = Pitch.parse(f"{plan.key.tonic}4").midi % 12
        scale = HarmonyChecker.MINOR if plan.key.mode == "minor" else HarmonyChecker.MAJOR
        borrowed = sorted(
            {
                span.chord.text
                for span in harmony.chords
                if (Pitch.parse(f"{span.chord.root}4").midi - tonic) % 12 not in scale
            }
        )
        if len(borrowed) <= profile.max_borrowed:
            return []
        return [
            (
                f"{len(borrowed)} chords leave the key of {plan.key.tonic} {plan.key.mode} "
                f"({', '.join(borrowed)}); {profile.title} allows {profile.max_borrowed}"
            )
        ]

    def _room(self, harmony: Harmony, sheet: LyricSheet, plan: SongPlan) -> list[str]:
        sung = [section for section in harmony.form if section.label not in self.UNSUNG]
        found: list[str] = []
        for section, words in zip(sung, sheet.sections, strict=False):
            syllables = sum(line.syllable_count for line in words.lines)
            room = (
                section.bars * plan.time.ticks_per_bar * self.MAX_SYLLABLES_PER_BEAT // Duration.PPQ
            )
            if syllables > room:
                found.append(
                    f"the {section.label.value} has {syllables} syllables and {section.bars} bars hold "
                    f"at most {room}; give it more bars"
                )
        return found
