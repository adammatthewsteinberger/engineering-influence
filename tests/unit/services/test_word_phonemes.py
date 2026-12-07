import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.services.word_phonemes import WordPhonemes

LEXICON = {
    "water": (("W", "AO1", "T", "ER0"),),
    "beautiful": (("B", "Y", "UW1", "T", "AH0", "F", "AH0", "L"),),
    "extra": (("EH1", "K", "S", "T", "R", "AH0"),),
    "fire": (("F", "AY1", "ER0"), ("F", "AY1", "R")),
    "sing": (("S", "IH1", "NG"),),
}


class Lexicon(PronunciationsInterface):
    __slots__ = ()

    def lookup(self, word: str) -> tuple[tuple[str, ...], ...]:
        return LEXICON.get(word, ())


phonemes = WordPhonemes(Lexicon())


@pytest.mark.parametrize(
    "word, count, expected",
    [
        ("water", 2, (("W", "AO1"), ("T", "ER0"))),
        ("beautiful", 3, (("B", "Y", "UW1"), ("T", "AH0"), ("F", "AH0", "L"))),
        ("extra", 2, (("EH1", "K"), ("S", "T", "R", "AH0"))),
        ("fire", 1, (("F", "AY1", "R"),)),
        ("fire", 2, (("F", "AY1"), ("ER0",))),
        ("sing", 1, (("S", "IH1", "NG"),)),
    ],
)
def test_the_phones_are_cut_at_the_vowels(
    word: str, count: int, expected: tuple[tuple[str, ...], ...]
) -> None:
    assert phonemes.syllables(word, count) == expected


def test_an_unknown_word_is_refused() -> None:
    with pytest.raises(ApplicationError) as caught:
        phonemes.syllables("zzz", 1)
    assert caught.value.code == "SCORE_UNWRITABLE"
    assert "does not know it" in caught.value.message


def test_a_word_sung_in_a_number_of_syllables_the_dictionary_lacks_is_refused() -> None:
    with pytest.raises(ApplicationError) as caught:
        phonemes.syllables("water", 3)
    assert "gives it [2]" in caught.value.message
