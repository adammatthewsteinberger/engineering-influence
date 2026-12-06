import pytest

from engineering_influence.infrastructure.pronunciation.cmu_dict_pronunciations import (
    CmuDictPronunciations,
)
from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.models.music.rhyme_key import RhymeKey
from engineering_influence.services.rhyme_key_finder import RhymeKeyFinder


@pytest.fixture
def finder(pronunciations: PronunciationsInterface) -> RhymeKeyFinder:
    return RhymeKeyFinder(pronunciations)


def test_the_key_starts_at_the_last_primary_stressed_vowel(finder: RhymeKeyFinder) -> None:
    assert finder.find("water") == RhymeKey(("W",), "AO", ("T", "ER"))


def test_a_secondary_stress_after_the_primary_does_not_move_the_key(finder: RhymeKeyFinder) -> None:
    assert finder.find("paybacks") == RhymeKey(("P",), "EY", ("B", "AE", "K", "S"))


def test_a_cluster_before_the_vowel_is_the_onset(finder: RhymeKeyFinder) -> None:
    assert finder.find("rain") == RhymeKey(("R",), "EY", ("N",))


def test_a_vowel_first_word_has_an_empty_onset(finder: RhymeKeyFinder) -> None:
    assert finder.find("enough") == RhymeKey(("N",), "AH", ("F",))
    assert finder.find("i") == RhymeKey((), "AY", ())


def test_a_word_with_no_stress_marks_uses_the_last_vowel(finder: RhymeKeyFinder) -> None:
    assert finder.find("the") == RhymeKey(("DH",), "AH", ())


def test_an_unknown_word_has_no_key(finder: RhymeKeyFinder) -> None:
    assert finder.find("zzyzx") is None


@pytest.mark.parametrize("word", ["", "  "])
def test_blank_has_no_key(word: str, finder: RhymeKeyFinder) -> None:
    assert finder.find(word) is None


def test_a_word_with_no_vowel_has_no_key(finder: RhymeKeyFinder) -> None:
    assert finder.find("hmm") is None
    assert finder.find_all("hmm") == ()


def test_every_distinct_pronunciation_gives_a_key(finder: RhymeKeyFinder) -> None:
    assert [key.tail for key in finder.find_all("tears")] == [("R", "Z"), ("R", "Z")] or len(
        finder.find_all("tears")
    ) == 2
    assert {key.vowel for key in finder.find_all("again")} == {"EH", "EY"}
    assert finder.find_all("zzyzx") == ()


def test_attached_punctuation_does_not_hide_a_word() -> None:
    real = RhymeKeyFinder(CmuDictPronunciations(lambda: "rain R EY1 N"))
    assert real.find("Rain,") == real.find("rain") == RhymeKey(("R",), "EY", ("N",))
