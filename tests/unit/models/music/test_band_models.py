"""BandNote, BandTrack and Arrangement: the band's parts, checked when they are built."""

import pytest

from engineering_influence.models.music.arrangement import Arrangement
from engineering_influence.models.music.band_note import BandNote
from engineering_influence.models.music.band_track import BandTrack

NOTE = BandNote(0, 240, 60, 90)


def test_a_band_note_holds_its_start_length_pitch_and_velocity() -> None:
    assert (NOTE.start_tick, NOTE.duration_ticks, NOTE.pitch, NOTE.velocity) == (0, 240, 60, 90)
    assert NOTE.end_tick == 240


@pytest.mark.parametrize(
    ("start", "length", "pitch", "velocity"),
    [
        (-1, 10, 60, 90),
        (0, 0, 60, 90),
        (0, 10, 128, 90),
        (0, 10, -1, 90),
        (0, 10, 60, 0),
        (0, 10, 60, 128),
    ],
)
def test_a_band_note_outside_midi_is_refused(
    start: int, length: int, pitch: int, velocity: int
) -> None:
    with pytest.raises(ValueError, match="a band note"):
        BandNote(start, length, pitch, velocity)


@pytest.mark.parametrize("bad", [True, 1.5, "1"])
def test_a_band_note_takes_whole_numbers_only(bad: object) -> None:
    with pytest.raises(ValueError, match="a band note"):
        BandNote(bad, 10, 60, 90)  # type: ignore[arg-type]


def test_a_band_track_holds_a_named_part_on_a_channel_with_a_program() -> None:
    track = BandTrack("piano", 0, 0, (NOTE,))
    assert (track.part, track.channel, track.program, track.notes) == ("piano", 0, 0, (NOTE,))


@pytest.mark.parametrize(
    ("part", "channel", "program", "notes"),
    [
        ("Piano", 0, 0, (NOTE,)),
        ("", 0, 0, (NOTE,)),
        ("piano", 16, 0, (NOTE,)),
        ("piano", -1, 0, (NOTE,)),
        ("piano", 0, 128, (NOTE,)),
        ("piano", 0, 0, ()),
        ("piano", 0, 0, (1,)),
        ("piano", 0, 0, [NOTE]),
    ],
)
def test_a_band_track_that_is_not_a_part_is_refused(
    part: str, channel: int, program: int, notes: object
) -> None:
    with pytest.raises(ValueError, match="a band track"):
        BandTrack(part, channel, program, notes)  # type: ignore[arg-type]


def test_an_arrangement_holds_its_seed_and_parts() -> None:
    piano, bass = BandTrack("piano", 0, 0, (NOTE,)), BandTrack("bass", 1, 33, (NOTE,))
    arrangement = Arrangement(7, (piano, bass))
    assert arrangement.seed == 7
    assert arrangement.parts == ("piano", "bass")
    assert arrangement.track("bass") is bass


def test_an_arrangement_refuses_a_missing_part() -> None:
    with pytest.raises(ValueError, match="no part 'drums'"):
        Arrangement(7, (BandTrack("piano", 0, 0, (NOTE,)),)).track("drums")


@pytest.mark.parametrize(
    "tracks",
    [
        (),
        ("piano",),
        (BandTrack("piano", 0, 0, (NOTE,)), BandTrack("piano", 1, 0, (NOTE,))),
        (BandTrack("piano", 0, 0, (NOTE,)), BandTrack("bass", 0, 33, (NOTE,))),
    ],
)
def test_an_arrangement_needs_parts_with_their_own_names_and_channels(tracks: object) -> None:
    with pytest.raises(ValueError, match="an arrangement"):
        Arrangement(7, tracks)  # type: ignore[arg-type]


@pytest.mark.parametrize("seed", [-1, 2**64, True, 1.5])
def test_an_arrangement_seed_is_a_64_bit_whole_number(seed: object) -> None:
    with pytest.raises(ValueError, match="an arrangement"):
        Arrangement(seed, (BandTrack("piano", 0, 0, (NOTE,)),))  # type: ignore[arg-type]
