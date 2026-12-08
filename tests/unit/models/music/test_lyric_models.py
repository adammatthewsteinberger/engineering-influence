import pytest

from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.section_label import SectionLabel

WATER = LyricWord(("wa", "ter"))
RUNS = LyricWord(("runs",))


def test_a_word_joins_its_syllables_and_counts_them() -> None:
    assert (WATER.text, WATER.syllable_count) == ("water", 2)


@pytest.mark.parametrize("parts", [(), ("",), (" ",), ("a b",), ("wa", 3), ["wa"]])
def test_a_word_is_a_non_empty_tuple_of_syllable_texts_without_spaces(parts: object) -> None:
    with pytest.raises(ValueError, match="parts"):
        LyricWord(parts)  # type: ignore[arg-type]


def test_a_line_reads_as_its_words_and_ends_on_the_last_one() -> None:
    line = LyricLine((WATER, RUNS))
    assert (line.text, line.syllable_count, line.end_word) == ("water runs", 3, "runs")


@pytest.mark.parametrize("words", [(), [WATER], ("water",)])
def test_a_line_is_a_non_empty_tuple_of_words(words: object) -> None:
    with pytest.raises(ValueError, match="words"):
        LyricLine(words)  # type: ignore[arg-type]


def test_a_section_has_a_label_and_lines() -> None:
    section = LyricSection(SectionLabel.CHORUS, (LyricLine((WATER,)),))
    assert section.label is SectionLabel.CHORUS


@pytest.mark.parametrize(
    ("label", "lines"),
    [
        ("chorus", (LyricLine((WATER,)),)),
        (SectionLabel.VERSE, ()),
        (SectionLabel.VERSE, [LyricLine((WATER,))]),
        (SectionLabel.VERSE, ("x",)),
    ],
)
def test_a_section_needs_a_section_label_and_lines(label: object, lines: object) -> None:
    with pytest.raises(ValueError, match="section"):
        LyricSection(label, lines)  # type: ignore[arg-type]


def test_a_sheet_has_a_title_and_sections() -> None:
    section = LyricSection(SectionLabel.VERSE, (LyricLine((WATER,)),))
    assert LyricSheet("Water", (section,)).title == "Water"


@pytest.mark.parametrize("title", ["", "  ", 3])
def test_a_sheet_needs_a_title(title: object) -> None:
    section = LyricSection(SectionLabel.VERSE, (LyricLine((WATER,)),))
    with pytest.raises(ValueError, match="title"):
        LyricSheet(title, (section,))  # type: ignore[arg-type]


@pytest.mark.parametrize("sections", [(), ["x"], ("x",)])
def test_a_sheet_needs_sections(sections: object) -> None:
    with pytest.raises(ValueError, match="sections"):
        LyricSheet("Water", sections)  # type: ignore[arg-type]
