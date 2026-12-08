import pytest

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.services.lyric_checker import LyricChecker
from engineering_influence.services.rhyme_classifier import RhymeClassifier
from engineering_influence.services.rhyme_key_finder import RhymeKeyFinder
from engineering_influence.services.rhyme_scheme_finder import RhymeSchemeFinder
from engineering_influence.services.syllable_stress import SyllableStress


@pytest.fixture
def checker(real_pronunciations: PronunciationsInterface) -> LyricChecker:
    keys = RhymeKeyFinder(real_pronunciations)
    return LyricChecker(
        SyllableStress(real_pronunciations), RhymeSchemeFinder(keys, RhymeClassifier())
    )


def line(text: str) -> LyricLine:
    return LyricLine(tuple(LyricWord(tuple(word.split("-"))) for word in text.split()))


def sheet(title: str, *sections: tuple[SectionLabel, list[str]]) -> LyricSheet:
    return LyricSheet(
        title,
        tuple(LyricSection(label, tuple(line(t) for t in lines)) for label, lines in sections),
    )


def codes(issues: tuple[QualityIssue, ...]) -> list[str]:
    return [i.code for i in issues]


GOOD = sheet(
    "Rain Falls",
    (
        SectionLabel.VERSE,
        ["the sky is grey", "the clouds drift by", "I wait all day", "and watch the sky"],
    ),
    (
        SectionLabel.CHORUS,
        ["rain falls down on me", "rain falls down on me", "set my spi-rit free", "rain falls"],
    ),
)


def test_a_clean_sheet_has_no_blocking_issue(checker: LyricChecker) -> None:
    assert not [i for i in checker.check(GOOD) if i.blocking]


def test_every_issue_names_the_lyrics_stage(checker: LyricChecker) -> None:
    bad = sheet("X", (SectionLabel.VERSE, ["wa-ter-s fell"]))
    assert {i.stage for i in checker.check(bad)} == {"lyrics"}


def test_a_title_missing_from_every_chorus_edge_line_blocks(checker: LyricChecker) -> None:
    bad = sheet("Golden Hour", (SectionLabel.CHORUS, ["one two", "middle line here", "three four"]))
    issue = next(i for i in checker.check(bad) if i.code == "LYRICS_TITLE_MISSING")
    assert issue.blocking


def test_the_title_in_the_first_or_last_chorus_line_passes(checker: LyricChecker) -> None:
    first = sheet("Rain Falls", (SectionLabel.CHORUS, ["Rain falls tonight", "other"]))
    last = sheet("Rain Falls", (SectionLabel.CHORUS, ["other", "Rain, falls!"]))
    assert "LYRICS_TITLE_MISSING" not in codes(checker.check(first))
    assert "LYRICS_TITLE_MISSING" not in codes(checker.check(last))


def test_a_song_with_no_chorus_is_not_asked_for_a_title_line(checker: LyricChecker) -> None:
    assert "LYRICS_TITLE_MISSING" not in codes(
        checker.check(sheet("Hymn", (SectionLabel.VERSE, ["be still"])))
    )


def test_a_known_word_split_into_the_wrong_number_of_syllables_blocks(
    checker: LyricChecker,
) -> None:
    bad = sheet("X", (SectionLabel.VERSE, ["wa-ter-s fell"]))
    issue = next(i for i in checker.check(bad) if i.code == "LYRICS_SYLLABLE_COUNT")
    assert issue.blocking
    assert "waters" in issue.detail or "wa-ter-s" in issue.detail


def test_a_word_with_any_dictionary_syllable_count_passes(checker: LyricChecker) -> None:
    for text in ("fi-re burns", "fire burns", "ev-ry-one"):
        issues = checker.check(sheet("X", (SectionLabel.VERSE, [text])))
        assert "LYRICS_SYLLABLE_COUNT" not in codes(issues), text


def test_a_word_the_singer_cannot_pronounce_blocks_once(checker: LyricChecker) -> None:
    issues = checker.check(sheet("X", (SectionLabel.VERSE, ["glorpnax glorpnax", "glorpnax"])))
    unknown = [i for i in issues if i.code == "LYRICS_UNKNOWN_WORD"]
    assert len(unknown) == 1
    assert unknown[0].blocking
    assert "'glorpnax'" in unknown[0].detail
    assert "space" in unknown[0].detail
    assert "write each word whole" in unknown[0].detail and "syllables" not in unknown[0].detail


def test_a_word_one_letter_from_a_dictionary_word_is_told_which_word(
    checker: LyricChecker,
) -> None:
    issues = checker.check(sheet("X", (SectionLabel.VERSE, ["Yellow-ning fields", "glorpnax"])))
    details = [i.detail for i in issues if i.code == "LYRICS_UNKNOWN_WORD"]
    assert any(
        "'Yellow-ning'" in d and d.endswith("; the dictionary has 'yellowing'") for d in details
    )
    assert any("'glorpnax'" in d and "; the dictionary has '" not in d for d in details)


def test_a_word_missing_one_letter_of_a_dictionary_word_is_told_which_word(
    checker: LyricChecker,
) -> None:
    # Run 17 wrote Per-chor-ate in all three drafts of song 3; perchlorate is one letter longer.
    issues = checker.check(sheet("X", (SectionLabel.VERSE, ["Per-chor-ate burns", "a lif"])))
    details = [i.detail for i in issues if i.code == "LYRICS_UNKNOWN_WORD"]
    assert any(
        "'Per-chor-ate'" in d and d.endswith("; the dictionary has 'perchlorate'") for d in details
    )
    short = next(d for d in details if "'lif'" in d)
    assert (
        1
        <= short.split("; the dictionary has ", 1)[1].count(" and ") + 1
        <= LyricChecker.MOST_NAMED
    )


def test_uneven_lines_in_a_section_warn(checker: LyricChecker) -> None:
    uneven = sheet(
        "X",
        (SectionLabel.VERSE, ["go", "I walk along the road to town again tonight", "go", "stay"]),
    )
    assert "LYRICS_UNEVEN_LINES" in codes(checker.check(uneven))
    assert "LYRICS_UNEVEN_LINES" not in codes(checker.check(GOOD))


def test_an_odd_number_of_lines_in_a_verse_or_chorus_warns(checker: LyricChecker) -> None:
    odd = sheet("X", (SectionLabel.VERSE, ["the sky is grey", "the clouds drift by", "I wait"]))
    assert "LYRICS_ODD_LINE_COUNT" in codes(checker.check(odd))
    bridge = sheet("X", (SectionLabel.BRIDGE, ["the sky is grey", "the clouds drift by", "I wait"]))
    assert "LYRICS_ODD_LINE_COUNT" not in codes(checker.check(bridge))


def test_four_lines_with_no_rhyme_warn(checker: LyricChecker) -> None:
    flat = sheet(
        "X",
        (
            SectionLabel.VERSE,
            ["the sky is grey", "a cold wind blows", "I walk on home", "the dog runs fast"],
        ),
    )
    assert "LYRICS_NO_RHYME" in codes(checker.check(flat))
    assert "LYRICS_NO_RHYME" not in codes(checker.check(GOOD))


def test_a_stock_rhyme_pair_warns(checker: LyricChecker) -> None:
    stock = sheet(
        "X",
        (SectionLabel.VERSE, ["I feel your love", "like stars above", "it is you", "it is true"]),
    )
    assert codes(checker.check(stock)).count("LYRICS_CLICHE_RHYME") == 2


def test_a_stock_pair_is_reported_once_however_often_it_repeats(checker: LyricChecker) -> None:
    repeated = sheet(
        "X",
        (
            SectionLabel.CHORUS,
            ["see the night", "see the light", "see the night", "see the light", "x"],
        ),
        (SectionLabel.CHORUS, ["see the night", "see the light"]),
    )
    assert codes(checker.check(repeated)).count("LYRICS_CLICHE_RHYME") == 1


def test_a_section_is_located_by_its_own_kind_and_count(checker: LyricChecker) -> None:
    uneven = ["go", "I walk along the road to town again tonight", "go", "stay"]
    bad = sheet(
        "X",
        (SectionLabel.VERSE, ["go", "go"]),
        (SectionLabel.CHORUS, uneven),
        (SectionLabel.VERSE, uneven),
    )
    details = [i.detail for i in checker.check(bad) if i.code == "LYRICS_UNEVEN_LINES"]
    assert details[0].startswith("chorus 1:")
    assert details[1].startswith("verse 2:")


@pytest.mark.parametrize(
    ("title", "line"),
    [
        ("Don\u2019t Stop", "don't stop"),
        ("Heart-Shaped Box", "heart-shaped box"),
        ("Oh-Oh", "oh-oh"),
        ("Twenty-Four Hours", "twen-ty-four hours"),
        ("24 Hours", "twen-ty-four hours"),
        ("Run (Reprise)", "run"),
        ("Caf\u00e9", "caf\u00e9"),
    ],
)
def test_a_title_matches_however_its_punctuation_is_written(
    checker: LyricChecker, title: str, line: str
) -> None:
    assert "LYRICS_TITLE_MISSING" not in codes(
        checker.check(sheet(title, (SectionLabel.CHORUS, [line, "other thing"])))
    )


@pytest.mark.parametrize(
    ("title", "line"),
    [("Love", "a glove in the snow"), ("Rain", "my brain is on a train"), ("I", "this is it")],
)
def test_a_title_must_match_whole_words(checker: LyricChecker, title: str, line: str) -> None:
    assert "LYRICS_TITLE_MISSING" in codes(
        checker.check(sheet(title, (SectionLabel.CHORUS, [line, "other thing"])))
    )


def test_a_title_with_no_letters_cannot_be_checked_and_is_not_blocked(
    checker: LyricChecker,
) -> None:
    assert "LYRICS_TITLE_MISSING" not in codes(
        checker.check(sheet("...", (SectionLabel.CHORUS, ["one", "two"])))
    )


def test_many_distinct_endings_do_not_crash_the_check(checker: LyricChecker) -> None:
    ends = [
        "cat",
        "dog",
        "sun",
        "tree",
        "house",
        "car",
        "book",
        "door",
        "rain",
        "light",
        "hand",
        "road",
        "ship",
        "stone",
        "king",
        "word",
        "girl",
        "milk",
        "desk",
        "fish",
        "cup",
        "bell",
        "wolf",
        "horse",
        "chair",
        "gold",
        "film",
    ]
    assert checker.check(sheet("X", (SectionLabel.BRIDGE, [f"the {w}" for w in ends])))


def test_a_word_a_model_overuses_warns_once_per_word(checker: LyricChecker) -> None:
    tells = sheet("X", (SectionLabel.VERSE, ["a tapestry of dreams", "a tapestry of night"]))
    tell = [i for i in checker.check(tells) if i.code == "LYRICS_AI_TELL"]
    assert len(tell) == 1
    assert "tapestry" in tell[0].detail
