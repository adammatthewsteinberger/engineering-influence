import pytest

from engineering_influence.models.music.time_signature import TimeSignature


@pytest.mark.parametrize(("n", "d"), [(4, 3), (4, 0), (0, 4), (-3, 4), (4, 64)])
def test_a_bad_meter_is_refused(n: int, d: int) -> None:
    with pytest.raises(ValueError, match="meter"):
        TimeSignature(n, d)


@pytest.mark.parametrize(
    ("n", "d", "ticks"), [(4, 4, 1920), (3, 4, 1440), (6, 8, 1440), (2, 2, 1920), (7, 8, 1680)]
)
def test_ticks_per_bar(n: int, d: int, ticks: int) -> None:
    assert TimeSignature(n, d).ticks_per_bar == ticks
