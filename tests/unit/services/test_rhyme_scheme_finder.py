import pytest

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.services.rhyme_classifier import RhymeClassifier
from engineering_influence.services.rhyme_key_finder import RhymeKeyFinder
from engineering_influence.services.rhyme_scheme_finder import RhymeSchemeFinder


@pytest.fixture
def finder(real_pronunciations: PronunciationsInterface) -> RhymeSchemeFinder:
    return RhymeSchemeFinder(RhymeKeyFinder(real_pronunciations), RhymeClassifier())


@pytest.mark.parametrize(
    ("words", "scheme"),
    [
        (("rain", "pain", "stone", "alone"), "AABB"),
        (("rain", "stone", "pain", "alone"), "ABAB"),
        (("rain", "stone", "sky", "pain"), "ABCA"),
        (("rain", "stone", "sky", "tree"), "ABCD"),
        (("pace", "maze", "pace", "base"), "AAAA"),
        (("rain", "zzyzx", "pain"), "A?A"),
        ((), ""),
    ],
)
def test_lines_are_lettered_by_their_end_rhymes(
    finder: RhymeSchemeFinder, words: tuple[str, ...], scheme: str
) -> None:
    assert finder.scheme(words) == scheme


def test_more_than_26_different_endings_each_get_their_own_letter(
    finder: RhymeSchemeFinder,
) -> None:
    words = (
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
    )
    scheme = finder.scheme(words)
    assert len(scheme) == 27
    assert len(set(scheme)) == 27
    assert scheme[0] != scheme[26]
