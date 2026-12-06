import pytest

from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.tempo import Tempo


def test_ticks_must_be_positive() -> None:
    for ticks in (0, -480):
        with pytest.raises(ValueError, match="positive"):
            Duration(ticks)


def test_a_quarter_note_is_one_beat_and_ppq_ticks() -> None:
    assert Duration.PPQ == 480
    assert Duration(480).beats == 1.0
    assert Duration(240).beats == 0.5


def test_seconds_follow_the_tempo() -> None:
    assert Duration(480).seconds(Tempo(120)) == pytest.approx(0.5)
    assert Duration(1920).seconds(Tempo(60)) == pytest.approx(4.0)
