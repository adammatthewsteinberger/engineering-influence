# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Writes the band's parts under a score: drums, bass and the genre's chord instruments, played a little by hand."""

from hashlib import sha256
from typing import ClassVar

from engineering_influence.models.music.arrangement import Arrangement
from engineering_influence.models.music.band_note import BandNote
from engineering_influence.models.music.band_track import BandTrack
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.interfaces.arranger_interface import ArrangerInterface
from engineering_influence.services.interfaces.drum_grooves_interface import (
    DrumGroovesInterface,
)

Raw = tuple[int, int, int, int]  # start tick, ticks, pitch, velocity


class Arranger(ArrangerInterface):
    """Each instrument of the genre is a part named for its General MIDI family. A bass-family instrument plays the
    chord's bass note on the first beat and its fifth on the next, and so on; an organ, strings, an ensemble or a pad
    holds the chord; a guitar plays it as an arpeggio of eighths; any other plays it on every beat. The drums play the
    genre's groove in every bar.

    The notes are placed by hand, deterministically. A genre's swing delays the off-beat eighths of a simple meter by a
    third of the gap at full swing; every note drifts a few ticks and varies a little in velocity; a chorus is played
    harder than a verse. What drifts and by how much comes from a hash of the seed, the part and the note, so the
    result depends on nothing but the score, the genre and the seed, never on the clock or on the order of the work."""

    INTERVALS: ClassVar[dict[str, tuple[int, ...]]] = {
        "": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10),
        "dim": (0, 3, 6), "dim7": (0, 3, 6, 9), "aug": (0, 4, 8), "sus2": (0, 2, 7), "sus4": (0, 5, 7),
        "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9), "9": (0, 4, 7, 10, 14), "m9": (0, 3, 7, 10, 14),
        "maj9": (0, 4, 7, 11, 14), "add9": (0, 4, 7, 14), "m7b5": (0, 3, 6, 10), "5": (0, 7),
    }  # fmt: skip
    FAMILIES: ClassVar[tuple[str, ...]] = (
        "piano", "mallets", "organ", "guitar", "bass", "strings", "ensemble", "brass", "reed", "pipe",
        "synth_lead", "synth_pad", "synth_effects", "ethnic", "percussive", "sound_effects",
    )  # fmt: skip
    HELD: ClassVar[frozenset[str]] = frozenset({"organ", "strings", "ensemble", "synth_pad"})
    DYNAMICS: ClassVar[dict[SectionLabel, float]] = {
        SectionLabel.INTRO: 0.8,
        SectionLabel.VERSE: 0.85,
        SectionLabel.PRE_CHORUS: 0.92,
        SectionLabel.CHORUS: 1.0,
        SectionLabel.BRIDGE: 0.9,
        SectionLabel.OUTRO: 0.8,
    }
    DRUM_CHANNEL: ClassVar[int] = 9
    EIGHTH: ClassVar[int] = 240
    RELEASE: ClassVar[int] = 10
    JITTER: ClassVar[int] = 5
    WOBBLE: ClassVar[int] = 8
    BASS_LOW: ClassVar[int] = 28
    COMPING_ROOT: ClassVar[int] = 48
    SWING_GAP: ClassVar[int] = 80  # a triplet swing moves the off-beat eighth from 240 to 320 ticks

    def __init__(self, grooves: DrumGroovesInterface) -> None:
        """Take the drum patterns from `grooves`."""
        self._grooves = grooves

    def arrange(self, score: Score, profile: GenreProfile, seed: int) -> Arrangement:
        """The genre's instruments and its drums, placed under the score."""
        channels = iter(c for c in range(16) if c != self.DRUM_CHANNEL)
        counts: dict[str, int] = {}
        tracks: list[BandTrack] = []
        for program in profile.instrumentation:
            family = self.FAMILIES[program // 8]
            counts[family] = counts.get(family, 0) + 1
            part = family if counts[family] == 1 else f"{family}_{counts[family]}"
            raw = self._bass(score) if family == "bass" else self._chords(score, family)
            tracks.append(
                BandTrack(
                    part, next(channels), program, self._play(score, profile, seed, part, raw)
                )
            )
        if profile.drum_groove != "none":
            raw = self._drums(score, profile.drum_groove)
            tracks.append(
                BandTrack(
                    "drums", self.DRUM_CHANNEL, 0, self._play(score, profile, seed, "drums", raw)
                )
            )
        return Arrangement(seed, tuple(tracks))

    def _beat(self, time: TimeSignature) -> int:
        """The ticks in a beat: a dotted quarter in six-eight and twelve-eight, else the written beat."""
        return 720 if self._compound(time) else 4 * 480 // time.denominator

    @staticmethod
    def _compound(time: TimeSignature) -> bool:
        return time.denominator == 8 and time.numerator in (6, 12)

    @staticmethod
    def _pitch_class(name: str) -> int:
        return Pitch.parse(f"{name}4").midi % 12

    def _drums(self, score: Score, groove: str) -> list[Raw]:
        hits = self._grooves.hits(groove, score.time)
        bar = score.time.ticks_per_bar
        return [
            (b * bar + tick, 120, note, velocity)
            for b in range(score.total_ticks // bar)
            for tick, note, velocity in hits
        ]

    def _bass(self, score: Score) -> list[Raw]:
        """The chord's bass note on the first beat of the chord and its fifth on the next, and so on, in the low octave."""
        beat = self._beat(score.time)
        raw: list[Raw] = []
        for span in score.harmony.chords:
            root = self._pitch_class(span.chord.bass or span.chord.root)
            chord_root = self._pitch_class(span.chord.root)
            fifth = next((i for i in self.INTERVALS[span.chord.quality] if i in (6, 7, 8)), 7)
            for k, start in enumerate(range(span.start_tick, span.end_tick, beat)):
                pitch_class = root if k % 2 == 0 else (chord_root + fifth) % 12
                length = min(beat, span.end_tick - start) * 9 // 10
                raw.append(
                    (start, max(1, length), self.BASS_LOW + (pitch_class - self.BASS_LOW) % 12, 90)
                )
        return raw

    def _chords(self, score: Score, family: str) -> list[Raw]:
        """The chord held, arpeggiated or struck on every beat, by the instrument's family."""
        beat = self._beat(score.time)
        raw: list[Raw] = []
        for span in score.harmony.chords:
            tones = self._tones(span.chord)
            if family in self.HELD:
                raw += [
                    (span.start_tick, max(1, span.duration.ticks - self.RELEASE), p, 60)
                    for p in tones
                ]
            elif family == "guitar":
                for k, start in enumerate(range(span.start_tick, span.end_tick, self.EIGHTH)):
                    length = min(self.EIGHTH, span.end_tick - start) * 9 // 10
                    raw.append((start, max(1, length), tones[k % len(tones)], 70))
            else:
                for start in range(span.start_tick, span.end_tick, beat):
                    length = max(1, min(beat, span.end_tick - start) * 9 // 10)
                    raw += [(start, length, p, 72) for p in tones]
        return raw

    def _tones(self, chord: ChordSymbol) -> list[int]:
        root = self.COMPING_ROOT + self._pitch_class(chord.root)
        return [root + interval for interval in self.INTERVALS[chord.quality]]

    def _play(
        self, score: Score, profile: GenreProfile, seed: int, part: str, raw: list[Raw]
    ) -> tuple[BandNote, ...]:
        """Swing, drift and vary the notes, and keep every one inside the song."""
        swung = profile.swing > 0 and score.time.denominator in (1, 2, 4)
        sections = score.section_spans()
        last = score.total_ticks - 1
        notes: list[BandNote] = []
        for tick, length, pitch, velocity in raw:
            scale = next((self.DYNAMICS[label] for label, a, b in sections if a <= tick < b), 1.0)
            start = tick + (
                round(profile.swing * self.SWING_GAP) if swung and tick % 480 == 240 else 0
            )
            start += self._wobble(seed, part, tick, pitch, "time", self.JITTER)
            start = min(max(start, 0), last)
            loud = round(velocity * scale) + self._wobble(
                seed, part, tick, pitch, "loud", self.WOBBLE
            )
            notes.append(
                BandNote(
                    start,
                    max(1, min(length, score.total_ticks - start)),
                    pitch,
                    min(max(loud, 1), 127),
                )
            )
        return tuple(sorted(self._unoverlapped(notes), key=lambda n: (n.start_tick, n.pitch)))

    @staticmethod
    def _unoverlapped(notes: list[BandNote]) -> list[BandNote]:
        """No pitch sounds twice at once: a synthesizer's note-off ends every voice of a key, so a note that is still
        sounding when the same pitch strikes again (a swung eighth, a very short chord) is cut at the new strike, and a
        second strike at the very same tick is dropped."""
        kept: list[BandNote] = []
        for note in sorted(notes, key=lambda n: (n.pitch, n.start_tick)):
            last = kept[-1] if kept else None
            if last is not None and last.pitch == note.pitch and last.end_tick > note.start_tick:
                if note.start_tick == last.start_tick:
                    continue
                kept[-1] = BandNote(
                    last.start_tick, note.start_tick - last.start_tick, last.pitch, last.velocity
                )
            kept.append(note)
        return kept

    @staticmethod
    def _wobble(seed: int, part: str, tick: int, pitch: int, kind: str, size: int) -> int:
        """A whole number from -size to size that depends only on its arguments."""
        digest = sha256(f"{seed}:{part}:{tick}:{pitch}:{kind}".encode()).digest()
        unit = int.from_bytes(digest[:8], "big") / 2**64
        return round((unit - 0.5) * 2 * size)
