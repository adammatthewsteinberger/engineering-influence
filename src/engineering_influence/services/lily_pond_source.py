# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Writes a score as LilyPond source."""

from typing import ClassVar

from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.note_piece import NotePiece
from engineering_influence.models.music.score import Score
from engineering_influence.services.interfaces.lily_pond_source_interface import (
    LilyPondSourceInterface,
)
from engineering_influence.services.interfaces.note_splitter_interface import NoteSplitterInterface
from engineering_influence.services.interfaces.pitch_speller_interface import PitchSpellerInterface
from engineering_influence.services.interfaces.word_grouper_interface import WordGrouperInterface


class LilyPondSource(LilyPondSourceInterface):
    """A lead sheet: chord names above a staff, the lyrics under it. The text is written directly (never through
    ``musicxml2ly``) so the staff, the chords and the words come from one score and cannot drift apart.

    A melody that sits below middle C is written in the treble clef with an 8 under it (``treble_8``): LilyPond takes
    each pitch as sung and prints it an octave up, so a man's line lies on the staff instead of on ledger lines.

    The melody is one named voice and the lyrics follow it, so a held syllable is a slur and an extender (``__``)
    instead of a syllable per note; a word's syllables are joined by ``--``. Lyric words are quoted, with the quote and
    the backslash escaped, so any text the lyric parser keeps is safe."""

    VERSION: ClassVar[str] = "2.24.0"
    VALUES: ClassVar[dict[int, str]] = {
        1920: "1", 960: "2", 480: "4", 240: "8", 120: "16", 60: "32", 30: "64",
        2880: "1.", 1440: "2.", 720: "4.", 360: "8.", 180: "16.", 90: "32.",
    }  # fmt: skip
    QUALITIES: ClassVar[dict[str, str]] = {
        "": "", "m": ":m", "7": ":7", "maj7": ":maj7", "m7": ":m7", "dim": ":dim", "dim7": ":dim7",
        "aug": ":aug", "sus2": ":sus2", "sus4": ":sus4", "6": ":6", "m6": ":m6", "9": ":9", "m9": ":m9",
        "maj9": ":maj9", "add9": ":3.5.9", "m7b5": ":m7.5-", "5": ":5",
    }  # fmt: skip

    def __init__(
        self,
        splitter: NoteSplitterInterface,
        speller: PitchSpellerInterface,
        words: WordGrouperInterface,
    ) -> None:
        """Use the splitter, the speller and the word grouper."""
        self._splitter = splitter
        self._speller = speller
        self._words = words

    def write(self, score: Score) -> str:
        """The source of one score block with chord names, a staff and lyrics."""
        key, time = score.key, score.time
        mode = "minor" if key.mode == "minor" else "major"
        clef = '\\clef "treble_8"\n      ' if score.low else ""
        head = (
            f"{clef}\\key {self._name(key.tonic[0], {'#': 1, 'b': -1}.get(key.tonic[1:], 0))} \\{mode}\n"
            f"      \\time {time.numerator}/{time.denominator}\n"
            f"      \\tempo 4 = {score.tempo.bpm}\n"
        )
        lines = [
            f'\\version "{self.VERSION}"',
            "",
            f'\\header {{ title = "{self._quote(score.title)}" tagline = ##f }}',
            "",
            "\\score {",
            "  <<",
            f"    \\new ChordNames {{ \\chordmode {{ {self._chords(score)} }} }}",
            '    \\new Staff { \\new Voice = "melody" {',
            "      " + head.rstrip("\n"),
            self._staff(score),
            "    } }",
            f'    \\new Lyrics \\lyricsto "melody" {{ {self._lyrics(score)} }}',
            "  >>",
            "  \\layout { }",
            "}",
        ]
        return "\n".join(lines) + "\n"

    def _staff(self, score: Score) -> str:
        bar = score.time.ticks_per_bar
        marks = {
            start: label.value.replace("_", " ").capitalize()
            for label, start, _ in score.section_spans()
        }
        rows: list[str] = []
        row: list[str] = []
        for piece in self._splitter.pieces(score):
            if piece.start_tick in marks:
                row.append(f'\\mark "{self._quote(marks[piece.start_tick])}"')
            row.append(self._piece(score, piece))
            if piece.end_tick % bar == 0:
                rows.append("      " + " ".join(row) + " |")
                row = []
        return "\n".join(rows)

    def _piece(self, score: Score, piece: NotePiece) -> str:
        length = self.VALUES[piece.ticks]
        if piece.pitch is None:
            return f"r{length}"
        step, alter, octave = self._speller.spell(piece.pitch, score.key)
        marks = octave - 3
        octave_text = "'" * marks if marks > 0 else "," * -marks
        text = f"{self._name(step, alter)}{octave_text}{length}"
        if piece.slur_stop:
            text += ")"
        if piece.tie_next:
            text += "~"
        if piece.slur_start:
            text += "("
        return text

    def _chords(self, score: Score) -> str:
        parts: list[str] = []
        cursor = 0
        for span in score.harmony.chords:
            parts += [f"s{self.VALUES[n]}" for _, n in self._cut(cursor, span.start_tick, score)]
            cut = self._cut(span.start_tick, span.end_tick, score)
            parts.append(self._chord(span.chord, self.VALUES[cut[0][1]]))
            parts += [f"s{self.VALUES[n]}" for _, n in cut[1:]]
            cursor = span.end_tick
        return " ".join(parts)

    def _cut(self, start: int, end: int, score: Score) -> tuple[tuple[int, int], ...]:
        return self._splitter.split(start, end - start, score.time) if end > start else ()

    def _chord(self, chord: ChordSymbol, length: str) -> str:
        root = self._name(chord.root[0], {"#": 1, "b": -1}.get(chord.root[1:], 0))
        bass = ""
        if chord.bass:
            bass = "/+" + self._name(chord.bass[0], {"#": 1, "b": -1}.get(chord.bass[1:], 0))
        return f"{root}{length}{self.QUALITIES[chord.quality]}{bass}"

    def _lyrics(self, score: Score) -> str:
        held = {p.syllable_index for p in self._splitter.pieces(score) if p.melisma}
        out: list[str] = []
        for word in self._words.words(score):
            for index in word:
                out.append(f'"{self._quote(score.syllables[index].text)}"')
                if index != word[-1]:
                    out.append("--")
                elif index in held:
                    out.append("__")
        return " ".join(out)

    @staticmethod
    def _name(step: str, alter: int) -> str:
        return step.lower() + ("is" * alter if alter > 0 else "es" * -alter)

    @staticmethod
    def _quote(text: str) -> str:
        return text.replace("\\", "\\\\").replace('"', '\\"')
