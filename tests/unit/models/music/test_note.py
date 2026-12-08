import pytest

from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.note import Note
from engineering_influence.models.music.pitch import Pitch


def test_end_tick_is_start_plus_duration() -> None:
    assert Note(Pitch(60), 480, Duration(240)).end_tick == 720


def test_start_must_not_be_negative() -> None:
    with pytest.raises(ValueError, match="start"):
        Note(Pitch(60), -1, Duration(240))


def test_syllable_index_is_none_or_not_negative() -> None:
    assert Note(Pitch(60), 0, Duration(240)).syllable_index is None
    assert Note(Pitch(60), 0, Duration(240), 0).syllable_index == 0
    with pytest.raises(ValueError, match="syllable"):
        Note(Pitch(60), 0, Duration(240), -1)


@pytest.mark.parametrize("start", [True, 0.5, "0"])
def test_start_must_be_a_whole_number_of_ticks(start: object) -> None:
    with pytest.raises(ValueError, match="start"):
        Note(Pitch(60), start, Duration(240))  # type: ignore[arg-type]


@pytest.mark.parametrize("index", [True, 1.0])
def test_syllable_index_must_be_a_whole_number(index: object) -> None:
    with pytest.raises(ValueError, match="syllable"):
        Note(Pitch(60), 0, Duration(240), index)  # type: ignore[arg-type]
