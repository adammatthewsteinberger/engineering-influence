import pytest

from engineering_influence.infrastructure.pronunciation.cmu_dict_pronunciations import (
    CmuDictPronunciations,
)

TEXT = """;;; a comment
a AH0
a(2) EY1
aalborg AO1 L B AO0 R G # place, danish
rain R EY1 N
don't D OW1 N T
cat K AE1 T
kiss K IH1 S
tomas T OW0 M AA1 S
glide G L AY1 D
stop S T AA1 P
sky S K AY1
pie P AY1
redd R EH1 D
box B AA1 K S
it's IH1 T S

"""


def test_every_pronunciation_of_a_word_comes_back_in_file_order() -> None:
    pronunciations = CmuDictPronunciations(lambda: TEXT)
    assert pronunciations.lookup("a") == (("AH0",), ("EY1",))


def test_a_trailing_comment_is_not_part_of_the_phones() -> None:
    assert CmuDictPronunciations(lambda: TEXT).lookup("aalborg") == (
        ("AO1", "L", "B", "AO0", "R", "G"),
    )


def test_lookup_ignores_case_and_surrounding_space() -> None:
    assert CmuDictPronunciations(lambda: TEXT).lookup("  RAIN ") == (("R", "EY1", "N"),)


def test_an_unknown_word_has_no_pronunciations() -> None:
    assert CmuDictPronunciations(lambda: TEXT).lookup("zzyzx") == ()


def test_the_text_is_read_once() -> None:
    calls: list[int] = []

    def read() -> str:
        calls.append(1)
        return TEXT

    pronunciations = CmuDictPronunciations(read)
    pronunciations.lookup("a")
    pronunciations.lookup("rain")
    assert len(calls) == 1


def test_the_vendored_dictionary_loads_and_knows_common_words() -> None:
    pronunciations = CmuDictPronunciations()
    assert pronunciations.lookup("water")[0] == ("W", "AO1", "T", "ER0")
    assert pronunciations.lookup("rhyme")[0][-1] == "M"


def test_curly_apostrophes_and_attached_punctuation_are_ignored() -> None:
    pronunciations = CmuDictPronunciations(lambda: TEXT)
    assert pronunciations.lookup("don\u2019t") == (("D", "OW1", "N", "T"),)
    assert pronunciations.lookup("\u201cRain,\u201d") == (("R", "EY1", "N"),)
    assert pronunciations.lookup("rain?!") == (("R", "EY1", "N"),)
    assert pronunciations.lookup("---") == ()


def test_a_possessive_is_the_word_with_the_sound_english_gives_its_s() -> None:
    pronunciations = CmuDictPronunciations(lambda: TEXT)
    assert pronunciations.lookup("rain's") == (("R", "EY1", "N", "Z"),)
    assert pronunciations.lookup("Cat\u2019s") == (("K", "AE1", "T", "S"),)
    assert pronunciations.lookup("kiss's") == (("K", "IH1", "S", "IH0", "Z"),)


def test_the_dictionarys_own_entry_for_a_word_with_s_comes_first() -> None:
    assert CmuDictPronunciations(lambda: TEXT).lookup("it's") == (("IH1", "T", "S"),)


def test_the_possessive_of_an_unknown_word_is_unknown() -> None:
    pronunciations = CmuDictPronunciations(lambda: TEXT)
    assert pronunciations.lookup("zzyzx's") == ()
    assert pronunciations.lookup("'s") == ()


def test_an_accented_letter_is_read_as_the_plain_one() -> None:
    assert CmuDictPronunciations(lambda: TEXT).lookup("Tom\u00e1s") == (
        ("T", "OW0", "M", "AA1", "S"),
    )


@pytest.mark.parametrize(
    ("word", "phones"),
    [
        ("rains", ("R", "EY1", "N", "Z")),
        ("cats", ("K", "AE1", "T", "S")),
        ("kisses", ("K", "IH1", "S", "IH0", "Z")),
        ("boxes", ("B", "AA1", "K", "S", "IH0", "Z")),
        ("skies", ("S", "K", "AY1", "Z")),
        ("pies", ("P", "AY1", "Z")),
        ("rained", ("R", "EY1", "N", "D")),
        ("kissed", ("K", "IH1", "S", "T")),
        ("glided", ("G", "L", "AY1", "D", "IH0", "D")),
        ("stopped", ("S", "T", "AA1", "P", "T")),
        ("raining", ("R", "EY1", "N", "IH0", "NG")),
        ("gliding", ("G", "L", "AY1", "D", "IH0", "NG")),
        ("stopping", ("S", "T", "AA1", "P", "IH0", "NG")),
    ],
)
def test_a_regular_ending_on_a_word_the_dictionary_has_is_read_by_rule(
    word: str, phones: tuple[str, ...]
) -> None:
    assert CmuDictPronunciations(lambda: TEXT).lookup(word)[0] == phones


@pytest.mark.parametrize("word", ["zzyzxs", "zzyzxed", "zzyzxing", "ing", "es", "s", "reddus"])
def test_an_ending_on_a_word_the_dictionary_lacks_is_unknown(word: str) -> None:
    assert CmuDictPronunciations(lambda: TEXT).lookup(word) == ()
