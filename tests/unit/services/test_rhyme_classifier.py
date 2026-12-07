from collections.abc import Callable

import pytest

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.models.music.rhyme_key import RhymeKey
from engineering_influence.models.music.rhyme_type import RhymeType
from engineering_influence.services.rhyme_classifier import RhymeClassifier
from engineering_influence.services.rhyme_key_finder import RhymeKeyFinder

classifier = RhymeClassifier()


@pytest.fixture
def kind(pronunciations: PronunciationsInterface) -> Callable[[str, str], RhymeType]:
    finder = RhymeKeyFinder(pronunciations)

    def classify(a: str, b: str) -> RhymeType:
        first, second = finder.find(a), finder.find(b)
        assert first is not None
        assert second is not None
        return classifier.classify(first, second)

    return classify


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("rain", "pain", RhymeType.PERFECT),
        ("go", "know", RhymeType.PERFECT),
        ("pain", "pane", RhymeType.IDENTICAL),
        ("rape", "tape", RhymeType.PERFECT),
        ("pace", "base", RhymeType.PERFECT),
        ("pace", "maze", RhymeType.FAMILY),
        ("rape", "rate", RhymeType.FAMILY),
        ("pain", "paint", RhymeType.ADDITIVE),
        ("paint", "pain", RhymeType.SUBTRACTIVE),
        ("pay", "paid", RhymeType.ADDITIVE),
        ("rain", "late", RhymeType.ASSONANCE),
        ("love", "move", RhymeType.CONSONANCE),
        ("rain", "root", RhymeType.NONE),
        ("bike", "rain", RhymeType.NONE),
    ],
)
def test_two_words_are_classified_by_what_they_share(
    a: str, b: str, expected: RhymeType, kind: Callable[[str, str], RhymeType]
) -> None:
    assert kind(a, b) is expected


def test_classification_is_symmetric_except_additive_and_subtractive(
    kind: Callable[[str, str], RhymeType],
) -> None:
    for a, b in [("rain", "pain"), ("pace", "maze"), ("love", "move"), ("rain", "late")]:
        assert kind(a, b) is kind(b, a)


def test_a_family_pair_needs_every_final_phone_to_match_or_share_a_family() -> None:
    a = RhymeKey(("P",), "EY", ("M", "T"))
    b = RhymeKey(("P",), "EY", ("N", "D"))
    c = RhymeKey(("P",), "EY", ("N", "S"))
    assert classifier.classify(a, b) is RhymeType.FAMILY
    assert classifier.classify(a, c) is RhymeType.ASSONANCE


def test_a_different_reduced_vowel_after_the_stress_still_rhymes(
    kind: Callable[[str, str], RhymeType],
) -> None:
    assert kind("beautiful", "dutiful") is RhymeType.PERFECT


def test_the_strongest_pairing_of_all_pronunciations_wins(
    pronunciations: PronunciationsInterface,
) -> None:
    finder = RhymeKeyFinder(pronunciations)
    assert classifier.best(finder.find_all("tears"), finder.find_all("years")) is RhymeType.PERFECT
    assert classifier.best(finder.find_all("again"), finder.find_all("rain")) is RhymeType.PERFECT
    assert classifier.best(finder.find_all("rain"), finder.find_all("root")) is RhymeType.NONE
    assert classifier.best((), finder.find_all("rain")) is RhymeType.NONE
