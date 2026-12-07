import pytest

from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.metric_grid import MetricGrid

grid = MetricGrid()


@pytest.mark.parametrize(
    "numerator, denominator, tick, weight",
    [
        (4, 4, 0, 2),
        (4, 4, 480, 1),
        (4, 4, 960, 2),
        (4, 4, 1440, 1),
        (4, 4, 240, 0),
        (4, 4, 1920, 2),
        (3, 4, 0, 2),
        (3, 4, 480, 1),
        (3, 4, 960, 1),
        (2, 4, 480, 1),
        (5, 4, 1920, 1),
        (6, 8, 0, 2),
        (6, 8, 720, 1),
        (6, 8, 240, 0),
        (12, 8, 1440, 2),
        (12, 8, 2160, 1),
        (3, 8, 240, 1),
        (6, 4, 480, 1),
    ],
)
def test_a_beat_has_a_weight(numerator: int, denominator: int, tick: int, weight: int) -> None:
    assert grid.weight(TimeSignature(numerator, denominator), tick) == weight


def test_a_note_on_a_beat_is_heard_there() -> None:
    assert grid.felt(TimeSignature(4, 4), 960, frozenset()) == (960, 2)


def test_a_note_one_subdivision_early_anticipates_the_beat() -> None:
    assert grid.felt(TimeSignature(4, 4), 1680, frozenset()) == (1920, 2)
    assert grid.felt(TimeSignature(4, 4), 240, frozenset()) == (480, 1)


def test_a_beat_that_is_struck_cannot_be_anticipated() -> None:
    assert grid.felt(TimeSignature(4, 4), 1680, frozenset({1920})) == (1680, 0)


def test_a_note_far_from_a_beat_is_off_the_beat() -> None:
    assert grid.felt(TimeSignature(4, 4), 100, frozenset()) == (100, 0)


def test_a_compound_meter_anticipates_by_an_eighth() -> None:
    assert grid.felt(TimeSignature(6, 8), 480, frozenset()) == (720, 1)
