# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A song written out: its melody, the lyric syllables it carries and the chords under it."""

from dataclasses import dataclass
from typing import ClassVar

from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.interfaces.score_interface import ScoreInterface
from engineering_influence.models.music.key_signature import KeySignature
from engineering_influence.models.music.note import Note
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.tempo import Tempo
from engineering_influence.models.music.time_signature import TimeSignature


@dataclass(frozen=True, slots=True)
class Score(ScoreInterface):
    """One melody line, the syllables it sings and the harmony under it. Every later stage reads only this.

    The notes are in time order with no overlap, so a gap between two of them is a rest. Each syllable is carried by
    exactly one note, in order, and a note with no syllable holds the one before it. Nothing runs past the last
    bar of the form."""

    MIDDLE_C: ClassVar[int] = 60

    title: str
    key: KeySignature
    time: TimeSignature
    tempo: Tempo
    harmony: Harmony
    syllables: tuple[Syllable, ...]
    notes: tuple[Note, ...]

    def __post_init__(self) -> None:
        """Refuse a score whose parts do not fit together."""
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("a score has a title")
        parts = (
            (self.key, KeySignature),
            (self.time, TimeSignature),
            (self.tempo, Tempo),
            (self.harmony, Harmony),
        )
        if any(not isinstance(value, kind) for value, kind in parts):
            raise ValueError("a score has a key, a time signature, a tempo and a harmony")
        if (
            not isinstance(self.syllables, tuple)
            or not self.syllables
            or any(not isinstance(s, Syllable) for s in self.syllables)
        ):
            raise ValueError("syllables is a non-empty tuple of Syllable")
        if (
            not isinstance(self.notes, tuple)
            or not self.notes
            or any(not isinstance(n, Note) for n in self.notes)
        ):
            raise ValueError("notes is a non-empty tuple of Note")
        for before, after in zip(self.notes, self.notes[1:], strict=False):
            if after.start_tick < before.end_tick:
                raise ValueError("notes are in time order and do not overlap")
        if (
            self.notes[-1].end_tick > self.total_ticks
            or self.harmony.chords[-1].end_tick > self.total_ticks
        ):
            raise ValueError("the notes and chords end inside the last bar of the form")
        carried = [n.syllable_index for n in self.notes if n.syllable_index is not None]
        if self.notes[0].syllable_index is None or carried != list(range(len(self.syllables))):
            raise ValueError("every syllable is carried by exactly one note, in order")

    @property
    def total_ticks(self) -> int:
        """The length of the song in ticks: every bar of the form."""
        return sum(s.bars for s in self.harmony.form) * self.time.ticks_per_bar

    @property
    def seconds(self) -> float:
        """The length of the song in seconds."""
        return self.tempo.seconds(self.total_ticks)

    @property
    def centre(self) -> float:
        """Where the melody sits: its pitches as MIDI numbers, each weighted by how long its note lasts."""
        total = sum(n.duration.ticks for n in self.notes)
        return sum(n.pitch.midi * n.duration.ticks for n in self.notes) / total

    @property
    def low(self) -> bool:
        """True when the melody sits below middle C, as a man's voice does. A lead sheet writes such a melody in the
        treble clef with an 8 under it, an octave above where it sounds, so it lies on the staff instead of on ledger
        lines below it."""
        return self.centre < self.MIDDLE_C

    def chord_at(self, tick: int) -> ChordSymbol | None:
        """The chord sounding at ``tick``, or None where no chord is written."""
        for span in self.harmony.chords:
            if span.start_tick <= tick < span.end_tick:
                return span.chord
        return None

    def section_spans(self) -> tuple[tuple[SectionLabel, int, int], ...]:
        """Each section's label with the tick it starts and the tick it ends."""
        spans: list[tuple[SectionLabel, int, int]] = []
        start = 0
        for section in self.harmony.form:
            end = start + section.bars * self.time.ticks_per_bar
            spans.append((section.label, start, end))
            start = end
        return tuple(spans)

    def groups(self) -> tuple[tuple[Note, ...], ...]:
        """The notes that sing each syllable: the note that carries it and any notes that hold it."""
        sung: list[list[Note]] = []
        for note in self.notes:
            if note.syllable_index is None:
                sung[-1].append(note)
            else:
                sung.append([note])
        return tuple(tuple(group) for group in sung)
