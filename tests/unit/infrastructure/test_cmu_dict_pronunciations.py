from engineering_influence.infrastructure.pronunciation.cmu_dict_pronunciations import (
    CmuDictPronunciations,
)

TEXT = """;;; a comment
a AH0
a(2) EY1
aalborg AO1 L B AO0 R G # place, danish
rain R EY1 N
don't D OW1 N T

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
