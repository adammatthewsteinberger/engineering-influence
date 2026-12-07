# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Cuts a score's notes and rests into pieces a page can show."""

from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.note_piece import NotePiece
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.interfaces.note_splitter_interface import NoteSplitterInterface


class NoteSplitter(NoteSplitterInterface):
    """A written note is one value (a whole, half, quarter ... down to a 64th, or such a value with one dot) inside one
    bar. A longer note, or one over a barline, becomes tied pieces, longest first. A score's gaps become rests the
    same way, and the last rest runs to the end of the form so every bar is full.

    Every start and length must be a multiple of 30 ticks (a 64th note). A triplet or any finer length is refused
    instead of rounded, because rounding would change the tune."""

    GRID: ClassVar[int] = 30
    VALUES: ClassVar[tuple[int, ...]] = (
        2880, 1920, 1440, 960, 720, 480, 360, 240, 180, 120, 90, 60, 30,
    )  # fmt: skip

    def split(
        self, start_tick: int, ticks: int, time: TimeSignature
    ) -> tuple[tuple[int, int], ...]:
        """The ``(start, length)`` of each piece of the stretch, none crossing a barline."""
        if start_tick % self.GRID or ticks % self.GRID:
            raise ApplicationError(
                code="SCORE_UNWRITABLE",
                message=(
                    f"the score cannot be written out: the note, rest or chord of {ticks} ticks at tick {start_tick} is not a "
                    f"multiple of {self.GRID} ticks (a 64th note); triplets and finer lengths are not supported"
                ),
                http_status=422,
            )
        bar = time.ticks_per_bar
        pieces: list[tuple[int, int]] = []
        cursor, end = start_tick, start_tick + ticks
        while cursor < end:
            room = min(end - cursor, bar - cursor % bar)
            length = next(v for v in self.VALUES if v <= room)
            pieces.append((cursor, length))
            cursor += length
        return tuple(pieces)

    def pieces(self, score: Score) -> tuple[NotePiece, ...]:
        """Every note and rest of the score as pieces, from tick 0 to the end of the last bar."""
        held = self._held(score)
        out: list[NotePiece] = []
        cursor = 0
        for note in score.notes:
            out += self._rests(cursor, note.start_tick, score.time)
            spans = self.split(note.start_tick, note.duration.ticks, score.time)
            slur_start, slur_stop, melisma = held.get(note.start_tick, (False, False, False))
            for number, (start, length) in enumerate(spans):
                last = number == len(spans) - 1
                first = number == 0
                out.append(
                    NotePiece(
                        start,
                        length,
                        note.pitch,
                        syllable_index=note.syllable_index if first else None,
                        tie_next=not last,
                        slur_start=slur_start and first,
                        slur_stop=slur_stop and last,
                        melisma=melisma and first,
                    )
                )
            cursor = note.end_tick
        return tuple(out + self._rests(cursor, score.total_ticks, score.time))

    def _rests(self, start: int, end: int, time: TimeSignature) -> list[NotePiece]:
        if end <= start:
            return []
        return [NotePiece(s, n, None) for s, n in self.split(start, end - start, time)]

    @staticmethod
    def _held(score: Score) -> dict[int, tuple[bool, bool, bool]]:
        """For each note that starts or ends a held syllable: where a slur starts, where it stops, and the melisma mark."""
        held: dict[int, tuple[bool, bool, bool]] = {}
        for group in score.groups():
            if len(group) > 1:
                held[group[0].start_tick] = (True, False, True)
                held[group[-1].start_tick] = (False, True, False)
        return held
