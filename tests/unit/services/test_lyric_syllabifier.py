"""LyricSyllabifier: a word the dictionary knows is split into a syllable count the dictionary gives it, so the melody
gets one note for each: a word left whole, or split into a count no pronunciation has, takes the nearest count the
dictionary gives; a word whose split the dictionary allows and a word it does not know are left as written."""

import pytest

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.services.lyric_syllabifier import LyricSyllabifier
from engineering_influence.services.syllable_stress import SyllableStress


@pytest.fixture
def splitter(real_pronunciations: PronunciationsInterface) -> LyricSyllabifier:
    return LyricSyllabifier(SyllableStress(real_pronunciations))


def sheet(*lines: str) -> LyricSheet:
    return LyricSheet(
        "Walls and Leaks",
        (
            LyricSection(
                SectionLabel.VERSE,
                tuple(
                    LyricLine(tuple(LyricWord(tuple(w.split("-"))) for w in line.split()))
                    for line in lines
                ),
            ),
        ),
    )


def written(result: LyricSheet) -> list[str]:
    return [
        " ".join("-".join(w.parts) for w in line.words)
        for section in result.sections
        for line in section.lines
    ]


@pytest.mark.parametrize(
    ("word", "count", "parts"),
    [
        ("ticking", 2, ("tick", "ing")),
        ("numbers", 2, ("num", "bers")),
        ("pressure", 2, ("pres", "sure")),
        ("water", 2, ("wa", "ter")),
        ("Silence", 2, ("Si", "lence")),
        ("being", 2, ("be", "ing")),
        ("idea", 3, ("i", "de", "a")),
        ("singing", 2, ("sing", "ing")),
        ("father", 2, ("fa", "ther")),
        ("Oxygen", 3, ("O", "xy", "gen")),
        ("rhythm", 2, ("rhy", "thm")),
        ("couldn't", 2, ("could", "n't")),
        ("didn't", 2, ("did", "n't")),
        ("wouldn't", 3, ("wo", "uld", "n't")),
        ("quiet", 2, ("qui", "et")),
        ("Quiet", 2, ("Qui", "et")),
        ("equal", 2, ("e", "qual")),
        ("liquid", 2, ("li", "quid")),
    ],
)
def test_a_word_is_spelled_as_that_many_syllables(
    splitter: LyricSyllabifier, word: str, count: int, parts: tuple[str, ...]
) -> None:
    assert splitter.spell(word, count) == parts


@pytest.mark.parametrize(
    "word",
    ["a", "strengths", "queueing", "aeiou", "brrr", "Arcadia", "Planitia", "beautiful", "hmm"],
)
@pytest.mark.parametrize("count", [2, 3, 4, 5])
def test_spelling_always_gives_the_count_and_keeps_every_letter(
    splitter: LyricSyllabifier, word: str, count: int
) -> None:
    parts = splitter.spell(word, count)
    assert "".join(parts) == word
    if len(word) >= count:
        assert len(parts) == count and all(parts)
    else:
        assert parts == (word,)


def test_whole_words_are_split_and_the_rest_left_as_written(splitter: LyricSyllabifier) -> None:
    result = splitter.split(
        sheet(
            "the ticking numbers drop",
            "wa-ter on the pressure",
            "fire and vibey stay",
            "O-pen-ning every door",
        )
    )
    assert written(result) == [
        "the tick-ing num-bers drop",
        "wa-ter on the pres-sure",
        "fire and vibey stay",
        "O-pen-ning e-very door",
    ]
    assert result.title == "Walls and Leaks"
    assert result.sections[0].label is SectionLabel.VERSE


def test_a_word_split_into_a_count_the_dictionary_does_not_give_is_split_again(
    splitter: LyricSyllabifier,
) -> None:
    result = splitter.split(sheet("we can't ar-ri-ve with-ou-t them", "fi-r-e and wa-t-e-r"))
    assert written(result) == ["we can't ar-rive wi-thout them", "fi-re and wa-ter"]


def test_a_sheet_with_nothing_to_split_comes_back_unchanged(splitter: LyricSyllabifier) -> None:
    original = sheet("rain falls on me", "wa-ter in the dark")
    assert splitter.split(original) == original


def counted(result: LyricSheet) -> list[list[tuple[str, int]]]:
    return [
        [(w.text, w.syllable_count) for w in line.words]
        for section in result.sections
        for line in section.lines
    ]


def test_words_a_hyphen_joins_are_sung_as_the_words_they_are(splitter: LyricSyllabifier) -> None:
    result = splitter.split(
        sheet("Low-tide on Wheat-roots", "Dust-laced Sky-turns-brown", "the red-dust")
    )
    assert counted(result) == [
        [("Low", 1), ("tide", 1), ("on", 1), ("Wheat", 1), ("roots", 1)],
        [("Dust", 1), ("laced", 1), ("Sky", 1), ("turns", 1), ("brown", 1)],
        [
            ("the", 1),
            ("red", 1),
            ("dust", 1),
        ],  # run 16: "reddus" was misread as redd + s, a near miss
    ]


def test_a_short_function_word_joined_by_a_hyphen_is_a_word_too(splitter: LyricSyllabifier) -> None:
    result = splitter.split(sheet("we-see the sun-is-gone", "Hold-on to-the-end"))
    assert counted(result) == [
        [("we", 1), ("see", 1), ("the", 1), ("sun", 1), ("is", 1), ("gone", 1)],
        [("Hold", 1), ("on", 1), ("to", 1), ("the", 1), ("end", 1)],
    ]


@pytest.mark.parametrize(
    "word",
    [
        "O-pen-ning",  # openning is opening with a letter doubled, so it is a misspelling
        "com-ming",
        "wind-dow",  # window with a letter doubled, though wind and dow are both in the dictionary
        "plan-net",
        "Yellow-ning",  # yellowing with a letter added, though yellow and ning are both in the dictionary (run 15)
        "a-sil-ent",  # silent with a letter added, though a is a function word
        "Tide-turn-ing",  # ing is only an ending
        "fir-ness",
        "Sky-ness",
        "A-minor",
        "be-low",  # a word the dictionary knows is not touched
    ],
)
def test_a_word_is_left_whole_unless_every_part_is_clearly_a_word(
    splitter: LyricSyllabifier, word: str
) -> None:
    assert written(splitter.split(sheet(f"the {word} falls"))) == [f"the {word} falls"]
