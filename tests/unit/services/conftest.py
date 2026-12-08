from collections.abc import Callable, Sequence

import pytest

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.models.music.chord_span import ChordSpan
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.form_section import FormSection
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.key_signature import KeySignature
from engineering_influence.models.music.note import Note
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.tempo import Tempo
from engineering_influence.models.music.time_signature import TimeSignature

WORDS: dict[str, tuple[tuple[str, ...], ...]] = {
    "water": (("W", "AO1", "T", "ER0"),),
    "the": (("DH", "AH0"),),
    "go": (("G", "OW1"),),
    "know": (("N", "OW1"),),
    "rain": (("R", "EY1", "N"),),
    "pain": (("P", "EY1", "N"),),
    "paint": (("P", "EY1", "N", "T"),),
    "pane": (("P", "EY1", "N"),),
    "pay": (("P", "EY1"),),
    "paid": (("P", "EY1", "D"),),
    "pace": (("P", "EY1", "S"),),
    "base": (("B", "EY1", "S"),),
    "maze": (("M", "EY1", "Z"),),
    "rape": (("R", "EY1", "P"),),
    "tape": (("T", "EY1", "P"),),
    "rate": (("R", "EY1", "T"),),
    "late": (("L", "EY1", "T"),),
    "root": (("R", "UW1", "T"),),
    "paybacks": (("P", "EY1", "B", "AE2", "K", "S"),),
    "a": (("AH0",), ("EY1",)),
    "i": (("AY1",),),
    "of": (("AH1", "V"),),
    "bike": (("B", "AY1", "K"),),
    "love": (("L", "AH1", "V"),),
    "move": (("M", "UW1", "V"),),
    "hmm": (("HH", "M"),),
    "our": (("AW1", "ER0"), ("AW1", "R")),
    "fire": (("F", "AY1", "ER0"), ("F", "AY1", "R")),
    "tears": (("T", "EH1", "R", "Z"), ("T", "IH1", "R", "Z")),
    "years": (("Y", "IH1", "R", "Z"),),
    "again": (("AH0", "G", "EH1", "N"), ("AH0", "G", "EY1", "N")),
    "beautiful": (("B", "Y", "UW1", "T", "AH0", "F", "AH0", "L"),),
    "dutiful": (("D", "UW1", "T", "IH0", "F", "AH0", "L"),),
    "heart": (("HH", "AA1", "R", "T"),),
    "shaped": (("SH", "EY1", "P", "T"),),
    "dont": (("D", "OW1", "N", "T"),),
    "don't": (("D", "OW1", "N", "T"),),
    "every": (("EH1", "V", "ER0", "IY0"), ("EH1", "V", "R", "IY0")),
    "enough": (("IH0", "N", "AH1", "F"),),
    "uh": (("AH1",),),
}


class FakePronunciations(PronunciationsInterface):
    __slots__ = ()

    def lookup(self, word: str) -> tuple[tuple[str, ...], ...]:
        return WORDS.get(word.strip().lower(), ())


@pytest.fixture
def pronunciations() -> PronunciationsInterface:
    return FakePronunciations()


@pytest.fixture(scope="session")
def real_pronunciations() -> PronunciationsInterface:
    from engineering_influence.infrastructure.pronunciation.cmu_dict_pronunciations import (
        CmuDictPronunciations,
    )

    return CmuDictPronunciations()


@pytest.fixture
def build_score() -> Callable[..., Score]:
    """A score from ``(midi, start_tick, ticks, syllable_index)`` notes.

    Syllables default to one stressed ``la`` per sung note, the form to one verse long enough for the notes, and the
    chords to a C chord in every bar."""

    def build(
        notes: Sequence[tuple[int, int, int, int | None]],
        syllables: Sequence[Syllable] | None = None,
        *,
        form: Sequence[tuple[SectionLabel, int]] | None = None,
        chords: Sequence[tuple[str, int, int]] | None = None,
        time: TimeSignature | None = None,
        bpm: int = 120,
        key: tuple[str, str] = ("C", "major"),
    ) -> Score:
        meter = time or TimeSignature(4, 4)
        bar = meter.ticks_per_bar
        sung = tuple(Note(Pitch(m), s, Duration(d), i) for m, s, d, i in notes)
        count = sum(n.syllable_index is not None for n in sung)
        words = tuple(syllables) if syllables else tuple(Syllable("la", 1) for _ in range(count))
        last = max(n.end_tick for n in sung)
        sections = list(form or [(SectionLabel.VERSE, max(1, -(-last // bar)))])
        total = sum(bars for _, bars in sections)
        spans = chords or [("C", i * bar, bar) for i in range(total)]
        harmony = Harmony(
            tuple(FormSection(label, bars) for label, bars in sections),
            tuple(ChordSpan(ChordSymbol.parse(c), s, Duration(d)) for c, s, d in spans),
        )
        return Score("Song", KeySignature(*key), meter, Tempo(bpm), harmony, words, sung)

    return build
