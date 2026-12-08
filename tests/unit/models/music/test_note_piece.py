import pytest

from engineering_influence.models.music.note_piece import NotePiece
from engineering_influence.models.music.pitch import Pitch

C4 = Pitch.parse("C4")


def test_a_piece_ends_where_its_length_runs_out() -> None:
    assert NotePiece(480, 240, C4).end_tick == 720


def test_a_note_may_carry_a_syllable_and_marks() -> None:
    piece = NotePiece(0, 480, C4, 2, tie_next=True, slur_start=True, melisma=True)
    assert piece.syllable_index == 2


@pytest.mark.parametrize(
    "start, ticks, pitch, syllable, flag",
    [
        (-1, 480, C4, None, False),
        (0, 0, C4, None, False),
        (True, 480, C4, None, False),
        (0, 480.0, C4, None, False),
        (0, 480, "C4", None, False),
        (0, 480, C4, -1, False),
        (0, 480, C4, True, False),
        (0, 480, C4, "1", False),
        (0, 480, C4, None, 1),
    ],
)
def test_a_piece_that_is_not_a_stretch_of_time_is_refused(
    start: object, ticks: object, pitch: object, syllable: object, flag: object
) -> None:
    with pytest.raises(ValueError, match="a note piece has"):
        NotePiece(start, ticks, pitch, syllable, tie_next=flag)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "marks",
    [
        {"syllable_index": 0},
        {"tie_next": True},
        {"slur_start": True},
        {"slur_stop": True},
        {"melisma": True},
    ],
)
def test_a_rest_carries_no_note_marks(marks: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="a rest carries"):
        NotePiece(0, 480, None, **marks)  # type: ignore[arg-type]
