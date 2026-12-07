from collections.abc import Callable

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.note_splitter import NoteSplitter

splitter = NoteSplitter()
FOUR = TimeSignature(4, 4)


@pytest.mark.parametrize(
    "start, ticks, meter, expected",
    [
        (0, 480, FOUR, [(0, 480)]),
        (0, 720, FOUR, [(0, 720)]),
        (0, 2880, FOUR, [(0, 1920), (1920, 960)]),
        (1440, 960, FOUR, [(1440, 480), (1920, 480)]),
        (0, 210, FOUR, [(0, 180), (180, 30)]),
        (0, 1440, TimeSignature(3, 4), [(0, 1440)]),
        (0, 1440, TimeSignature(6, 8), [(0, 1440)]),
        (240, 1680, FOUR, [(240, 1440), (1680, 240)]),
    ],
)
def test_a_stretch_is_cut_at_barlines_into_the_longest_written_values(
    start: int, ticks: int, meter: TimeSignature, expected: list[tuple[int, int]]
) -> None:
    assert list(splitter.split(start, ticks, meter)) == expected


@pytest.mark.parametrize("start, ticks", [(0, 100), (15, 480), (0, 160)])
def test_a_length_off_the_64th_grid_is_refused_not_rounded(start: int, ticks: int) -> None:
    with pytest.raises(ApplicationError) as caught:
        splitter.split(start, ticks, FOUR)
    assert caught.value.code == "SCORE_UNWRITABLE"
    assert caught.value.http_status == 422
    assert "64th note" in caught.value.message


def test_pieces_fill_the_form_with_rests_before_between_and_after(
    build_score: Callable[..., Score],
) -> None:
    score = build_score([(60, 480, 480, 0), (62, 1440, 240, 1)], form=None)
    got = [(p.start_tick, p.ticks, p.pitch is None) for p in splitter.pieces(score)]
    assert got == [
        (0, 480, True), (480, 480, False), (960, 480, True), (1440, 240, False), (1680, 240, True),
    ]  # fmt: skip


def test_a_note_over_a_barline_is_tied_pieces_and_only_the_first_has_the_syllable(
    build_score: Callable[..., Score],
) -> None:
    score = build_score([(60, 1440, 960, 0)])
    notes = [p for p in splitter.pieces(score) if p.pitch is not None]
    assert [(p.start_tick, p.ticks, p.tie_next, p.syllable_index) for p in notes] == [
        (1440, 480, True, 0),
        (1920, 480, False, None),
    ]


def test_a_note_that_fills_the_last_bar_leaves_no_trailing_rest(
    build_score: Callable[..., Score],
) -> None:
    score = build_score([(60, 0, 1920, 0)])
    pieces = splitter.pieces(score)
    assert [(p.start_tick, p.ticks) for p in pieces] == [(0, 1920)]


def test_a_held_syllable_is_a_slur_from_its_first_note_to_its_last(
    build_score: Callable[..., Score],
) -> None:
    syllables = (Syllable("la", 1), Syllable("la", 1))
    score = build_score(
        [(60, 0, 480, 0), (62, 480, 480, None), (64, 960, 480, None), (65, 1440, 480, 1)], syllables
    )
    flags = [(p.slur_start, p.slur_stop, p.melisma) for p in splitter.pieces(score) if p.pitch]
    assert flags == [
        (True, False, True),
        (False, False, False),
        (False, True, False),
        (False, False, False),
    ]


def test_a_held_note_that_ties_over_a_bar_puts_the_slur_stop_on_its_last_piece(
    build_score: Callable[..., Score],
) -> None:
    score = build_score([(60, 0, 480, 0), (62, 1440, 960, None)])
    pieces = [p for p in splitter.pieces(score) if p.pitch]
    assert [(p.slur_stop, p.tie_next) for p in pieces] == [
        (False, False),
        (False, True),
        (True, False),
    ]
