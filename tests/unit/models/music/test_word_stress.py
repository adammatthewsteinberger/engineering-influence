import pytest

from engineering_influence.models.music.word_stress import WordStress


def test_a_word_stress_keeps_its_fields() -> None:
    stress = WordStress("water", (1, 0))
    assert stress.stresses == (1, 0)
    assert stress.estimated is False
    assert stress.function_word is False


@pytest.mark.parametrize("word", ["", "  ", 3])
def test_a_blank_or_non_text_word_is_refused(word: object) -> None:
    with pytest.raises(ValueError, match="word"):
        WordStress(word, (1,))  # type: ignore[arg-type]


@pytest.mark.parametrize("stresses", [(), (3,), (True,), (1.0,), [1]])
def test_stresses_are_a_non_empty_tuple_of_0_1_or_2(stresses: object) -> None:
    with pytest.raises(ValueError, match="stresses"):
        WordStress("a", stresses)  # type: ignore[arg-type]


@pytest.mark.parametrize("field", ["estimated", "function_word"])
def test_the_flags_must_be_true_or_false(field: str) -> None:
    with pytest.raises(ValueError, match=field):
        WordStress("a", (1,), **{field: 1})  # type: ignore[arg-type]


def test_other_pronunciations_are_kept_as_alternatives() -> None:
    assert WordStress("fire", (1, 0), alternatives=((1,),)).alternatives == ((1,),)
    assert WordStress("rain", (1,)).alternatives == ()


@pytest.mark.parametrize("alternatives", [[(1,)], ((),), ((3,),), (1,)])
def test_alternatives_are_a_tuple_of_valid_patterns(alternatives: object) -> None:
    with pytest.raises(ValueError, match="alternatives"):
        WordStress("fire", (1, 0), alternatives=alternatives)  # type: ignore[arg-type]
