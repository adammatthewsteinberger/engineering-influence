# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Writes a score as a Standard MIDI File."""

import struct
from collections.abc import Sequence
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.arrangement import Arrangement
from engineering_influence.models.music.band_track import BandTrack
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.score import Score
from engineering_influence.services.interfaces.midi_writer_interface import MidiWriterInterface


class MidiWriter(MidiWriterInterface):
    """A format 1 file at 480 ticks to the quarter note, with three tracks. The first holds the title, time signature,
    tempo and key. The second holds the melody as notes on channel 1 at a fixed velocity, with each syllable as a lyric
    event (a hyphen ends a syllable that the next one continues, a space ends a word). The third holds the chords as
    marker events: a voicing is the arranger's job, not the writer's.

    The notes are exact, never rounded to the written grid, and nothing in the file depends on the clock."""

    VELOCITY: ClassVar[int] = 80
    DRUM_CHANNEL: ClassVar[int] = 9
    OFF, LYRIC, ON = 0, 1, 2

    def write(self, score: Score) -> bytes:
        """The file's bytes."""
        tracks = [self._conductor(score), self._melody(score), self._chords(score)]
        header = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), Duration.PPQ)
        return header + b"".join(self._chunk(events, score.total_ticks) for events in tracks)

    def write_band(
        self, score: Score, arrangement: Arrangement, parts: Sequence[str] | None = None
    ) -> bytes:
        """A format 1 file of the conductor track (with the seed as a text event) and the band's parts, or only `parts`."""
        if parts is not None and not parts:
            raise ValueError("write at least one part, or none named to write them all")
        chosen = arrangement.tracks if parts is None else tuple(arrangement.track(p) for p in parts)
        conductor = self._conductor(score) + [
            (0, 4, self._meta(0x01, f"seed {arrangement.seed}".encode()))
        ]
        tracks = [conductor, *(self._band_track(t) for t in chosen)]
        header = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), Duration.PPQ)
        return header + b"".join(self._chunk(events, score.total_ticks) for events in tracks)

    def _band_track(self, track: BandTrack) -> list[tuple[int, int, bytes]]:
        """A part's name, its program (the drum channel needs none: it is always the kit) and its notes."""
        events = [(0, 0, self._meta(0x03, track.part.encode("utf-8")))]
        if track.channel != self.DRUM_CHANNEL:
            events.append((0, self.LYRIC, bytes([0xC0 | track.channel, track.program])))
        for note in track.notes:
            events.append(
                (note.start_tick, self.ON, bytes([0x90 | track.channel, note.pitch, note.velocity]))
            )
            events.append((note.end_tick, self.OFF, bytes([0x80 | track.channel, note.pitch, 0])))
        return events

    def _conductor(self, score: Score) -> list[tuple[int, int, bytes]]:
        time, key = score.time, score.key
        if time.numerator > 255:
            raise ApplicationError(
                code="SCORE_UNWRITABLE",
                message=f"the score cannot be written out: a MIDI time signature holds at most 255 beats, not {time.numerator}",
                http_status=422,
            )
        beat = {1: 0, 2: 1, 4: 2, 8: 3, 16: 4, 32: 5}[time.denominator]
        minor = 1 if key.mode == "minor" else 0
        return [
            (0, 0, self._meta(0x03, score.title.encode("utf-8"))),
            (0, 1, self._meta(0x58, bytes([time.numerator, beat, 24, 8]))),
            (0, 2, self._meta(0x51, round(60_000_000 / score.tempo.bpm).to_bytes(3, "big"))),
            (0, 3, self._meta(0x59, bytes([key.sharps & 0xFF, minor]))),
        ]

    def _melody(self, score: Score) -> list[tuple[int, int, bytes]]:
        events = [(0, 0, self._meta(0x03, b"Melody"))]
        for note in score.notes:
            pitch = note.pitch.midi
            events.append((note.start_tick, self.ON, bytes([0x90, pitch, self.VELOCITY])))
            events.append((note.end_tick, self.OFF, bytes([0x80, pitch, 0])))
            if note.syllable_index is not None:
                events.append(
                    (
                        note.start_tick,
                        self.LYRIC,
                        self._meta(0x05, self._lyric(score, note.syllable_index)),
                    )
                )
        return events

    def _chords(self, score: Score) -> list[tuple[int, int, bytes]]:
        events = [(0, 0, self._meta(0x03, b"Chords"))]
        events += [
            (span.start_tick, 1, self._meta(0x06, span.chord.text.encode("utf-8")))
            for span in score.harmony.chords
        ]
        return events

    @staticmethod
    def _lyric(score: Score, index: int) -> bytes:
        more = index + 1 < len(score.syllables) and not score.syllables[index + 1].starts_word
        return (score.syllables[index].text + ("-" if more else " ")).encode("utf-8")

    @classmethod
    def _chunk(cls, events: list[tuple[int, int, bytes]], end: int) -> bytes:
        body = b""
        at = 0
        for tick, _, data in sorted(events, key=lambda e: (e[0], e[1])):
            body += cls._vlq(tick - at) + data
            at = tick
        body += cls._vlq(max(end - at, 0)) + cls._meta(0x2F, b"")
        return b"MTrk" + struct.pack(">I", len(body)) + body

    @classmethod
    def _meta(cls, kind: int, data: bytes) -> bytes:
        return bytes([0xFF, kind]) + cls._vlq(len(data)) + data

    @staticmethod
    def _vlq(value: int) -> bytes:
        out = [value & 0x7F]
        value >>= 7
        while value:
            out.append(0x80 | (value & 0x7F))
            value >>= 7
        return bytes(reversed(out))
