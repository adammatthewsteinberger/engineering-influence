import pytest

from engineering_influence.models.music.rhyme_key import RhymeKey


def test_a_rhyme_key_keeps_its_parts() -> None:
    key = RhymeKey(("R",), "EY", ("N",))
    assert (key.onset, key.vowel, key.tail) == (("R",), "EY", ("N",))


@pytest.mark.parametrize("vowel", ["", " ", "ey", "EY1", 3])
def test_the_vowel_is_an_uppercase_phone_without_a_stress_digit(vowel: object) -> None:
    with pytest.raises(ValueError, match="vowel"):
        RhymeKey((), vowel, ())  # type: ignore[arg-type]


@pytest.mark.parametrize("field", ["onset", "tail"])
@pytest.mark.parametrize("value", [["R"], ("",), (3,)])
def test_onset_and_tail_are_tuples_of_phones(field: str, value: object) -> None:
    with pytest.raises(ValueError, match=field):
        RhymeKey(**{"onset": (), "vowel": "EY", "tail": (), field: value})  # type: ignore[arg-type]
