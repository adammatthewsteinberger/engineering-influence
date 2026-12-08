"""A sung section: one section of a song's words with the bars under it, and where both sit in the whole song."""

import pytest

from engineering_influence.models.music.chord_span import ChordSpan
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.form_section import FormSection
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.sung_section import SungSection

BAR = 1920


def words(*sections: SectionLabel) -> LyricSheet:
    line = LyricLine((LyricWord(("wa", "ter")), LyricWord(("runs",))))
    return LyricSheet("Song", tuple(LyricSection(label, (line, line)) for label in sections))


def chords(*sections: FormSection) -> Harmony:
    return Harmony(sections, (ChordSpan(ChordSymbol.parse("C"), 0, Duration(BAR)),))


def section(**changes: object) -> SungSection:
    fields: dict[str, object] = {
        "number": 1,
        "lyrics": words(SectionLabel.VERSE),
        "harmony": chords(FormSection(SectionLabel.VERSE, 2)),
        "start_tick": BAR,
        "first_syllable": 6,
        "ticks": 2 * BAR,
    }
    fields.update(changes)
    return SungSection(**fields)  # type: ignore[arg-type]


def test_a_section_knows_its_label_and_how_many_syllables_it_sings() -> None:
    sung = section()
    assert sung.label is SectionLabel.VERSE and sung.syllables == 6


@pytest.mark.parametrize(
    "changes",
    [
        {"number": 0},
        {"number": True},
        {"lyrics": words(SectionLabel.VERSE, SectionLabel.CHORUS)},
        {"lyrics": "verse"},
        {
            "harmony": chords(
                FormSection(SectionLabel.VERSE, 1), FormSection(SectionLabel.CHORUS, 1)
            )
        },
        {"harmony": "C"},
        {"start_tick": -1},
        {"first_syllable": -1},
        {"first_syllable": 1.0},
        {"ticks": 0},
    ],
)
def test_a_section_refuses_what_cannot_be_one_sung_section(changes: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="a sung section"):
        section(**changes)
