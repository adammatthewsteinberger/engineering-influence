# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Cuts a song into the sections a model can set to a tune one at a time, and puts their notes back into the song."""

from dataclasses import replace
from itertools import pairwise
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.chord_span import ChordSpan
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.form_section import FormSection
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.note import Note
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.sung_section import SungSection
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.services.interfaces.song_sections_interface import (
    SongSectionsInterface,
)


class SongSections(SongSectionsInterface):
    """The sections of the form that are sung (every one but the intro and the outro) are paired in order with the
    sections of words, the rule the harmony check uses. A section's chords are the ones sounding inside its bars, cut
    at its edges and moved to start at its beat 0, so a model writing one section counts from 0 for both beats and
    syllables. A whole song's tune is too long for a small model to write in one answer; one section is not."""

    UNSUNG: ClassVar[frozenset[SectionLabel]] = frozenset({SectionLabel.INTRO, SectionLabel.OUTRO})
    OCTAVES: ClassVar[tuple[int, ...]] = (0, -12, 12)

    def split(
        self, sheet: LyricSheet, harmony: Harmony, time: TimeSignature
    ) -> tuple[SungSection, ...]:
        """The sung sections in order, each paired with its words; raise ALBUM_SECTIONS_MISMATCH when they do not pair."""
        bar = time.ticks_per_bar
        placed: list[tuple[FormSection, int]] = []
        start = 0
        for section in harmony.form:
            if section.label not in self.UNSUNG:
                placed.append((section, start))
            start += section.bars * bar
        if len(placed) != len(sheet.sections):
            raise ApplicationError(
                code="ALBUM_SECTIONS_MISMATCH",
                message=(
                    f"the harmony has {len(placed)} sung sections and the lyrics "
                    f"{len(sheet.sections)} section{'' if len(sheet.sections) == 1 else 's'} of words"
                ),
                http_status=409,
            )
        sections: list[SungSection] = []
        first = 0
        for number, ((form, begin), words) in enumerate(
            zip(placed, sheet.sections, strict=True), 1
        ):
            length = form.bars * bar
            sections.append(
                SungSection(
                    number,
                    replace(sheet, sections=(words,)),
                    Harmony((form,), self._chords(harmony, begin, begin + length)),
                    begin,
                    first,
                    length,
                )
            )
            first += sections[-1].syllables
        return tuple(sections)

    def voiced(
        self, notes: tuple[Note, ...], voice: VoiceProfile, previous: Pitch | None
    ) -> tuple[Note, ...]:
        """A small model writes a man's tune where it is notated, an octave above where it sounds (gpt-oss:20b put a
        baritone's sections at G3 to A4 for a voice that stops at E4; moved down an octave, 8 of 9 fitted). Moving a
        whole section by an octave keeps its tune, its rhythm and its chord tones, so the section is moved to the
        octave that fits the voice's hard range. When two octaves fit, the one starting nearest the note the section
        before ended on is taken, so the joined tune does not leap an octave between sections; with nothing before,
        the notes as written are kept if they fit. When no octave fits the whole section, it stays where it is, and
        each note still outside the voice is moved by an octave if that brings it inside (a tune that fits but for one
        note past an edge of the voice, as gpt-oss:20b wrote three times for one verse); the note keeps its name, so a
        chord tone stays one. A note no octave brings inside is left for the range check to report."""
        if not notes:
            return notes
        fitting = [
            shift
            for shift in self.OCTAVES
            if all(self._reaches(voice, note.pitch.midi + shift) for note in notes)
        ]
        if not fitting:
            return tuple(self._stray(note, voice) for note in notes)
        start = notes[0].pitch.midi
        shift = (
            fitting[0]
            if previous is None
            else min(fitting, key=lambda s: abs(start + s - previous.midi))
        )
        return tuple(replace(note, pitch=Pitch(note.pitch.midi + shift)) for note in notes)

    def _stray(self, note: Note, voice: VoiceProfile) -> Note:
        """The note as written if the voice reaches it, else moved by the one octave that brings it inside."""
        if voice.contains_hard(note.pitch):
            return note
        for shift in self.OCTAVES[1:]:
            if self._reaches(voice, note.pitch.midi + shift):
                return replace(note, pitch=Pitch(note.pitch.midi + shift))
        return note

    @staticmethod
    def _reaches(voice: VoiceProfile, midi: int) -> bool:
        """Whether a MIDI number is a pitch at all and inside the voice's hard range."""
        return 0 <= midi <= 127 and voice.contains_hard(Pitch(midi))

    def placed(self, notes: tuple[Note, ...], section: SungSection) -> tuple[Note, ...]:
        """Notes written from the section's beat 0 and syllable 0, moved to where the section sits in the song."""
        return tuple(
            replace(
                note,
                start_tick=note.start_tick + section.start_tick,
                syllable_index=None
                if note.syllable_index is None
                else note.syllable_index + section.first_syllable,
            )
            for note in notes
        )

    def problems(self, notes: tuple[Note, ...], section: SungSection) -> tuple[str, ...]:
        """Why the notes cannot stand for the section: the syllables they sing, the bars they fill, the overlaps."""
        found: list[str] = []
        count = section.syllables
        carried = [note.syllable_index for note in notes if note.syllable_index is not None]
        numbering = (
            f"number them 0 to {count - 1}, each on one note, in order, starting on the first note"
        )
        if len(carried) != count:
            found.append(
                f"it sings {len(carried)} syllables and the section has {count}; {numbering}"
            )
        elif carried != list(range(count)):
            found.append(f"the syllable numbers are out of order or repeated; {numbering}")
        elif notes[0].syllable_index is None:
            found.append("the first note holds nothing; start on syllable 0")
        end = max(note.end_tick for note in notes)
        if end > section.ticks:
            found.append(
                f"it runs to beat {self._beat(end)} and the section ends at beat {self._beat(section.ticks)}"
            )
        for before, after in pairwise(notes):
            if after.start_tick < before.end_tick:
                found.append(
                    f"the notes at beats {self._beat(before.start_tick)} and {self._beat(after.start_tick)} overlap"
                )
                break
        return tuple(found)

    @staticmethod
    def _chords(harmony: Harmony, begin: int, end: int) -> tuple[ChordSpan, ...]:
        """The chords sounding between `begin` and `end`, cut at both and moved to start at 0."""
        return tuple(
            ChordSpan(
                span.chord,
                max(span.start_tick, begin) - begin,
                Duration(min(span.end_tick, end) - max(span.start_tick, begin)),
            )
            for span in harmony.chords
            if span.start_tick < end and span.end_tick > begin
        )

    @staticmethod
    def _beat(ticks: int) -> str:
        return f"{ticks / Duration.PPQ:g}"
