"""DrumGrooves: the drum hits of one bar, by groove and meter."""

import pytest

from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.drum_grooves import DrumGrooves

grooves = DrumGrooves()
FOUR, THREE, SIX_EIGHT, TWELVE_EIGHT = (
    TimeSignature(4, 4),
    TimeSignature(3, 4),
    TimeSignature(6, 8),
    TimeSignature(12, 8),
)
KICK, SIDE, SNARE, HAT, FOOT, OPEN, RIDE = 36, 37, 38, 42, 44, 46, 51


def ticks(groove: str, time: TimeSignature, note: int) -> list[int]:
    return [tick for tick, n, _ in grooves.hits(groove, time) if n == note]


def test_no_groove_has_no_hits() -> None:
    assert grooves.hits("none", FOUR) == ()


def test_a_backbeat_kicks_on_one_snares_on_two_and_four_and_keeps_eighth_hats() -> None:
    assert ticks("backbeat", FOUR, KICK) == [0, 960]
    assert ticks("backbeat", FOUR, SNARE) == [480, 1440]
    assert ticks("backbeat", FOUR, HAT) == [0, 240, 480, 720, 960, 1200, 1440, 1680]


def test_four_on_the_floor_kicks_every_beat_with_open_hats_between() -> None:
    assert ticks("four_on_floor", FOUR, KICK) == [0, 480, 960, 1440]
    assert ticks("four_on_floor", FOUR, OPEN) == [240, 720, 1200, 1680]


def test_gospel_and_pocket_add_a_late_kick() -> None:
    assert ticks("gospel_backbeat", FOUR, KICK) == [0, 960, 1200]
    assert ticks("pocket", FOUR, KICK) == [0, 960, 1200]
    assert ticks("pocket", FOUR, HAT) == [0, 480, 960, 1440]


def test_half_time_snares_once_in_the_middle_of_the_bar() -> None:
    assert ticks("half_time", FOUR, KICK) == [0]
    assert ticks("half_time", FOUR, SNARE) == [960]
    assert ticks("half_time", THREE, SNARE) == [480]


def test_a_folk_pulse_strikes_the_stick_not_the_snare_and_has_no_hats() -> None:
    assert ticks("folk_pulse", FOUR, SIDE) == [480, 1440]
    assert ticks("folk_pulse", FOUR, SNARE) == []
    assert ticks("folk_pulse", FOUR, HAT) == []


def test_sparse_is_one_kick_and_one_stick() -> None:
    assert ticks("sparse", FOUR, KICK) == [0]
    assert ticks("sparse", FOUR, SIDE) == [960]


def test_swing_brushes_ride_the_skip_pattern_with_the_foot_on_two_and_four() -> None:
    assert ticks("swing_brushes", FOUR, RIDE) == [0, 480, 720, 960, 1440, 1680]
    assert ticks("swing_brushes", FOUR, FOOT) == [480, 1440]
    assert ticks("swing_brushes", FOUR, SNARE) == []


def test_a_waltz_bar_has_one_kick_and_two_backbeats() -> None:
    assert ticks("backbeat", THREE, KICK) == [0]
    assert ticks("backbeat", THREE, SNARE) == [480, 960]


def test_six_eight_and_twelve_eight_put_the_backbeat_on_the_second_dotted_beat() -> None:
    assert ticks("backbeat", SIX_EIGHT, KICK) == [0]
    assert ticks("backbeat", SIX_EIGHT, SNARE) == [720]
    assert ticks("backbeat", TWELVE_EIGHT, KICK) == [0, 1440]
    assert ticks("backbeat", TWELVE_EIGHT, SNARE) == [720, 2160]


def test_any_other_meter_gets_a_plain_pulse() -> None:
    five = TimeSignature(5, 4)
    assert ticks("backbeat", five, KICK) == [0]
    assert ticks("backbeat", five, HAT) == [0, 480, 960, 1440, 1920]
    assert ticks("backbeat", five, SNARE) == []
    assert ticks("none", five, HAT) == []


def test_a_groove_nobody_wrote_is_refused() -> None:
    with pytest.raises(ValueError, match="no groove 'polka'"):
        grooves.hits("polka", FOUR)


@pytest.mark.parametrize("groove", GenreProfile.GROOVES)
@pytest.mark.parametrize(
    "time", [FOUR, THREE, SIX_EIGHT, TWELVE_EIGHT, TimeSignature(7, 8), TimeSignature(2, 2)]
)
def test_every_hit_is_inside_the_bar_in_order_and_legal_midi(
    groove: str, time: TimeSignature
) -> None:
    hits = grooves.hits(groove, time)
    assert [h[0] for h in hits] == sorted(h[0] for h in hits)
    assert all(
        0 <= tick < time.ticks_per_bar and 0 <= note <= 127 and 1 <= v <= 127
        for tick, note, v in hits
    )
