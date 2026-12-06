import pytest

from engineering_influence.models.music.tempo import Tempo


@pytest.mark.parametrize("bpm", [29, 301, 0, -5])
def test_bpm_outside_30_to_300_is_refused(bpm: int) -> None:
    with pytest.raises(ValueError, match="30 to 300"):
        Tempo(bpm)


@pytest.mark.parametrize("bpm", [30, 120, 300])
def test_bpm_inside_the_band_is_kept(bpm: int) -> None:
    assert Tempo(bpm).bpm == bpm


def test_seconds_for_ticks() -> None:
    assert Tempo(120).seconds(960) == pytest.approx(1.0)
