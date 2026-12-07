import pytest

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.services.syllable_stress import SyllableStress


@pytest.fixture
def service(pronunciations: PronunciationsInterface) -> SyllableStress:
    return SyllableStress(pronunciations)


def test_a_known_word_takes_its_stress_from_the_dictionary(service: SyllableStress) -> None:
    result = service.of("Water")
    assert (result.stresses, result.estimated, result.function_word) == ((1, 0), False, False)


def test_secondary_stress_is_kept(service: SyllableStress) -> None:
    assert service.of("paybacks").stresses == (1, 2)


def test_the_first_pronunciation_wins(service: SyllableStress) -> None:
    assert service.of("every").stresses == (1, 0, 0)


@pytest.mark.parametrize("word", ["the", "of", "a", "I"])
def test_a_one_syllable_function_word_is_unstressed(word: str, service: SyllableStress) -> None:
    result = service.of(word)
    assert result.stresses == (0,)
    assert result.function_word is True


def test_a_content_word_with_one_syllable_keeps_its_stress(service: SyllableStress) -> None:
    assert service.of("rain").stresses == (1,)


@pytest.mark.parametrize(
    ("word", "count"),
    [
        ("sunlight", 2),
        ("table", 2),
        ("make", 1),
        ("yellow", 2),
        ("wonderful", 3),
        ("rhythm", 1),
        ("xyz", 1),
    ],
)
def test_an_unknown_word_is_estimated_by_vowel_groups(
    word: str, count: int, service: SyllableStress
) -> None:
    result = service.of(word)
    assert result.estimated is True
    assert len(result.stresses) == count
    assert result.stresses[0] == 1
    assert set(result.stresses[1:]) <= {0}


def test_an_unknown_function_word_is_still_flagged(service: SyllableStress) -> None:
    assert service.of("and").function_word is True


def test_a_word_with_no_vowel_in_the_dictionary_is_one_estimated_syllable(
    service: SyllableStress,
) -> None:
    result = service.of("hmm")
    assert (result.stresses, result.estimated) == ((1,), True)


def test_other_pronunciations_with_a_different_count_are_alternatives(
    service: SyllableStress,
) -> None:
    result = service.of("fire")
    assert (result.stresses, result.alternatives) == ((1, 0), ((1,),))


def test_a_function_word_with_a_one_syllable_variant_is_unstressed_in_that_variant(
    service: SyllableStress,
) -> None:
    result = service.of("our")
    assert (result.stresses, result.alternatives) == ((1, 0), ((0,),))


def test_attached_punctuation_and_curly_apostrophes_do_not_change_the_answer(
    service: SyllableStress,
) -> None:
    assert service.of("Rain,").stresses == (1,)
    assert service.of("don\u2019t").estimated is False
    assert service.of("love?").stresses == (1,)


def test_a_hyphenated_word_is_its_parts_joined(service: SyllableStress) -> None:
    result = service.of("heart-shaped")
    assert (result.stresses, result.estimated) == ((1, 1), False)
    assert service.of("heart-glorp").estimated is True


@pytest.mark.parametrize(
    ("word", "count"), [("faced", 1), ("loved", 1), ("wanted", 2), ("makes", 1), ("faces", 2)]
)
def test_the_estimate_drops_a_silent_e_before_d_and_s(
    word: str, count: int, service: SyllableStress
) -> None:
    assert len(service.of(word).stresses) == count


@pytest.mark.parametrize("token", ["", "  ", "\u2014", "&", "...", "1999"])
def test_a_token_with_no_letters_is_not_a_word(token: str, service: SyllableStress) -> None:
    with pytest.raises(ValueError, match="letters"):
        service.of(token)
