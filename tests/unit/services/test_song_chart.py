"""SongChart: the words numbered and stressed, the sections counted, the chords laid out bar by bar."""

import pytest

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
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
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.score_assembler import ScoreAssembler
from engineering_influence.services.song_chart import SongChart
from engineering_influence.services.syllable_stress import SyllableStress


def line(text: str) -> LyricLine:
    return LyricLine(tuple(LyricWord(tuple(w.split("-"))) for w in text.split()))


SHEET = LyricSheet(
    "Rain",
    (
        LyricSection(SectionLabel.VERSE, (line("the rain"), line("wa-ter"))),
        LyricSection(SectionLabel.CHORUS, (line("go"),)),
    ),
)


@pytest.fixture
def chart(pronunciations: PronunciationsInterface) -> SongChart:
    return SongChart(ScoreAssembler(SyllableStress(pronunciations)))


def test_every_syllable_is_numbered_through_the_song_and_a_primary_stress_is_upper_case(
    chart: SongChart,
) -> None:
    assert chart.lyrics(SHEET) == ("verse:\n  [0]the [1]RAIN\n  [2]WA-[3]ter\nchorus:\n  [4]GO")


def test_the_outline_counts_each_sections_lines_and_syllables(chart: SongChart) -> None:
    assert chart.outline(SHEET) == "verse: 2 lines, 4 syllables\nchorus: 1 lines, 1 syllables"


def chords(*names: str, bar: int = 1920) -> tuple[ChordSpan, ...]:
    return tuple(
        ChordSpan(ChordSymbol.parse(n), i * bar, Duration(bar)) for i, n in enumerate(names)
    )


def test_the_harmony_is_laid_out_bar_by_bar_with_its_length(chart: SongChart) -> None:
    harmony = Harmony(
        (FormSection(SectionLabel.INTRO, 1), FormSection(SectionLabel.VERSE, 2)),
        (
            *chords("C"),
            ChordSpan(ChordSymbol.parse("G"), 1920, Duration(960)),
            ChordSpan(ChordSymbol.parse("Am"), 2880, Duration(960)),
            ChordSpan(ChordSymbol.parse("F"), 3840, Duration(1920)),
        ),
    )
    assert chart.harmony(harmony, TimeSignature(4, 4)) == (
        "intro, bars 1 to 1:\n  bar 1, beat 0: C\n"
        "verse, bars 2 to 3:\n  bar 2, beat 4: G | Am\n  bar 3, beat 8: F\n"
        "3 bars of 4/4, 12 beats in all"
    )


def test_a_bar_of_an_uneven_meter_is_counted_in_quarter_notes(chart: SongChart) -> None:
    harmony = Harmony((FormSection(SectionLabel.VERSE, 2),), chords("C", "G", bar=1680))
    assert chart.harmony(harmony, TimeSignature(7, 8)).endswith("2 bars of 7/8, 7 beats in all")
    assert "bar 2, beat 3.5: G" in chart.harmony(harmony, TimeSignature(7, 8))


def test_a_bar_with_no_chord_is_shown_empty(chart: SongChart) -> None:
    harmony = Harmony((FormSection(SectionLabel.VERSE, 2),), chords("C"))
    assert "bar 2, beat 4: \n" in chart.harmony(harmony, TimeSignature(4, 4)) + "\n"


def test_a_secondary_stress_is_marked_too(chart: SongChart) -> None:
    sheet = LyricSheet("Pay", (LyricSection(SectionLabel.VERSE, (line("pay-backs"),)),))
    assert chart.lyrics(sheet) == "verse:\n  [0]PAY-[1]BACKS"
