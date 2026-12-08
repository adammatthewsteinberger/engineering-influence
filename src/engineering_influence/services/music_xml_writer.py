# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Writes a score as MusicXML 4.0."""

from html import escape
from typing import ClassVar

from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.note_piece import NotePiece
from engineering_influence.models.music.score import Score
from engineering_influence.services.interfaces.music_xml_writer_interface import (
    MusicXmlWriterInterface,
)
from engineering_influence.services.interfaces.note_splitter_interface import NoteSplitterInterface
from engineering_influence.services.interfaces.pitch_speller_interface import PitchSpellerInterface


class MusicXmlWriter(MusicXmlWriterInterface):
    """One part, one voice, one measure per bar, with divisions at 480 to the quarter so ticks are the durations.

    Chords are ``harmony`` elements put before the note they start in (with an ``offset`` when they start inside one);
    a syllable is a ``lyric`` with its ``syllabic`` value; a held syllable is a slur, with an extender when the word
    ends on it. The text is built by hand and escaped, so the writer has no XML parser to be tricked."""

    VALUES: ClassVar[dict[int, tuple[str, int]]] = {
        1920: ("whole", 0), 960: ("half", 0), 480: ("quarter", 0), 240: ("eighth", 0),
        120: ("16th", 0), 60: ("32nd", 0), 30: ("64th", 0), 2880: ("whole", 1),
        1440: ("half", 1), 720: ("quarter", 1), 360: ("eighth", 1), 180: ("16th", 1), 90: ("32nd", 1),
    }  # fmt: skip
    KINDS: ClassVar[dict[str, str]] = {
        "": "major", "m": "minor", "7": "dominant", "maj7": "major-seventh", "m7": "minor-seventh",
        "dim": "diminished", "dim7": "diminished-seventh", "aug": "augmented", "sus2": "suspended-second",
        "sus4": "suspended-fourth", "6": "major-sixth", "m6": "minor-sixth", "9": "dominant-ninth",
        "m9": "minor-ninth", "maj9": "major-ninth", "add9": "major", "m7b5": "half-diminished", "5": "power",
    }  # fmt: skip
    HEAD: ClassVar[str] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" '
        '"http://www.musicxml.org/dtds/partwise.dtd">\n'
    )

    def __init__(self, splitter: NoteSplitterInterface, speller: PitchSpellerInterface) -> None:
        """Use the splitter that cuts notes to bars and the speller that names pitches."""
        self._splitter = splitter
        self._speller = speller

    def write(self, score: Score) -> str:
        """The document."""
        pieces = self._splitter.pieces(score)
        harmony = self._harmony(score, pieces)
        bar = score.time.ticks_per_bar
        marks = {
            start // bar: label.value.replace("_", " ").capitalize()
            for label, start, _ in score.section_spans()
        }
        out = [self.HEAD + '<score-partwise version="4.0">']
        out.append(f"  <work><work-title>{escape(score.title)}</work-title></work>")
        out.append(
            "  <identification><encoding><software>engineering-influence</software></encoding></identification>"
        )
        out.append(
            '  <part-list><score-part id="P1"><part-name>Voice</part-name></score-part></part-list>'
        )
        out.append('  <part id="P1">')
        extend_open = False
        for measure in range(score.total_ticks // bar):
            out.append(f'    <measure number="{measure + 1}">')
            if measure == 0:
                out += self._attributes(score)
            if measure in marks:
                out.append(
                    f'      <direction placement="above"><direction-type><rehearsal>{escape(marks[measure])}</rehearsal></direction-type></direction>'
                )
            for index, piece in enumerate(pieces):
                if piece.start_tick // bar != measure:
                    continue
                for span_start, chord in harmony.get(index, []):
                    out.append(self._chord(chord, span_start - piece.start_tick))
                lines, extend_open = self._note(
                    score, piece, extend_open, index > 0 and pieces[index - 1].tie_next
                )
                out += lines
            out.append("    </measure>")
        out.append("  </part>")
        out.append("</score-partwise>")
        return "\n".join(out) + "\n"

    def _attributes(self, score: Score) -> list[str]:
        key = score.key
        return [
            "      <attributes>",
            f"        <divisions>{Duration.PPQ}</divisions>",
            f"        <key><fifths>{key.sharps}</fifths><mode>{key.mode}</mode></key>",
            f"        <time><beats>{score.time.numerator}</beats><beat-type>{score.time.denominator}</beat-type></time>",
            "        <clef><sign>G</sign><line>2</line>"
            + ("<clef-octave-change>-1</clef-octave-change>" if score.low else "")
            + "</clef>",
            "      </attributes>",
            f'      <direction placement="above"><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>{score.tempo.bpm}</per-minute></metronome></direction-type><sound tempo="{score.tempo.bpm}"/></direction>',
        ]

    @staticmethod
    def _harmony(
        score: Score, pieces: tuple[NotePiece, ...]
    ) -> dict[int, list[tuple[int, ChordSymbol]]]:
        """The chords to put before each piece, as the tick each starts and the chord."""
        placed: dict[int, list[tuple[int, ChordSymbol]]] = {}
        for span in score.harmony.chords:
            index = next(
                i for i, p in enumerate(pieces) if p.start_tick <= span.start_tick < p.end_tick
            )
            placed.setdefault(index, []).append((span.start_tick, span.chord))
        return placed

    def _chord(self, chord: ChordSymbol, offset: int) -> str:
        def root(name: str, tag: str) -> str:
            alter = {"#": 1, "b": -1}.get(name[1:], 0)
            step = f"<{tag}-step>{name[0]}</{tag}-step>"
            return step + (f"<{tag}-alter>{alter}</{tag}-alter>" if alter else "")

        text = f"<root>{root(chord.root, 'root')}</root>"
        text += f'<kind text="{escape(chord.quality)}">{self.KINDS[chord.quality]}</kind>'
        if chord.bass:
            text += f"<bass>{root(chord.bass, 'bass')}</bass>"
        if chord.quality == "add9":
            text += "<degree><degree-value>9</degree-value><degree-alter>0</degree-alter><degree-type>add</degree-type></degree>"
        if offset:
            text += f"<offset>{offset}</offset>"
        return f"      <harmony>{text}</harmony>"

    def _note(
        self, score: Score, piece: NotePiece, extend_open: bool, tied_from: bool
    ) -> tuple[list[str], bool]:
        kind, dots = self.VALUES[piece.ticks]
        tail = f"<voice>1</voice><type>{kind}</type>" + "<dot/>" * dots
        if piece.pitch is None:
            return [
                f"      <note><rest/><duration>{piece.ticks}</duration>{tail}</note>"
            ], extend_open
        step, alter, octave = self._speller.spell(piece.pitch, score.key)
        pitch = (
            f"<step>{step}</step>"
            + (f"<alter>{alter}</alter>" if alter else "")
            + f"<octave>{octave}</octave>"
        )
        ties = ('<tie type="stop"/>' if tied_from else "") + (
            '<tie type="start"/>' if piece.tie_next else ""
        )
        notations = "".join(
            part
            for flag, part in (
                (tied_from, '<tied type="stop"/>'),
                (piece.tie_next, '<tied type="start"/>'),
                (piece.slur_start, '<slur type="start" number="1"/>'),
                (piece.slur_stop, '<slur type="stop" number="1"/>'),
            )
            if flag
        )
        lyric = ""
        if piece.syllable_index is not None:
            syllable = score.syllables[piece.syllable_index]
            more = (
                piece.syllable_index + 1 < len(score.syllables)
                and not score.syllables[piece.syllable_index + 1].starts_word
            )
            syllabic = {
                (True, True): "begin",
                (True, False): "single",
                (False, True): "middle",
                (False, False): "end",
            }[(syllable.starts_word, more)]
            extend_open = piece.melisma and not more
            lyric = (
                f'<lyric number="1"><syllabic>{syllabic}</syllabic><text>{escape(syllable.text)}</text>'
                + ('<extend type="start"/>' if extend_open else "")
                + "</lyric>"
            )
        elif piece.slur_stop and extend_open:
            lyric = '<lyric number="1"><extend type="stop"/></lyric>'
            extend_open = False
        body = f"<pitch>{pitch}</pitch><duration>{piece.ticks}</duration>{ties}{tail}"
        if notations:
            body += f"<notations>{notations}</notations>"
        return [f"      <note>{body}{lyric}</note>"], extend_open
