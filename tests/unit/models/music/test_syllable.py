import pytest

from engineering_influence.models.music.syllable import Syllable


@pytest.mark.parametrize("stress", [-1, 3])
def test_stress_is_0_1_or_2(stress: int) -> None:
    with pytest.raises(ValueError, match="stress"):
        Syllable("the", stress)


def test_text_must_not_be_blank() -> None:
    with pytest.raises(ValueError, match="text"):
        Syllable("  ", 1)


def test_a_function_word_defaults_to_false() -> None:
    assert Syllable("sky", 1).function_word is False
    assert Syllable("the", 0, function_word=True).function_word is True


@pytest.mark.parametrize("stress", [True, 1.0, "1"])
def test_stress_must_be_a_whole_number(stress: object) -> None:
    with pytest.raises(ValueError, match="stress"):
        Syllable("sky", stress)  # type: ignore[arg-type]


def test_function_word_must_be_a_bool() -> None:
    with pytest.raises(ValueError, match="function_word"):
        Syllable("sky", 1, function_word=1)  # type: ignore[arg-type]


def test_word_and_line_flags_default_to_a_word_start_inside_a_line() -> None:
    syllable = Syllable("sky", 1)
    assert syllable.starts_word is True
    assert syllable.ends_line is False


@pytest.mark.parametrize("field", ["starts_word", "ends_line"])
def test_word_and_line_flags_must_be_bools(field: str) -> None:
    with pytest.raises(ValueError, match="starts_word"):
        Syllable("sky", 1, **{field: 1})  # type: ignore[arg-type]
