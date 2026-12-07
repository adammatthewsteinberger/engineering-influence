from collections.abc import Callable

import pytest
from amazing_grace import amazing_grace
from midi_reader import read

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.arrangement import Arrangement
from engineering_influence.models.music.band_note import BandNote
from engineering_influence.models.music.band_track import BandTrack
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.midi_writer import MidiWriter

writer = MidiWriter()


def test_the_file_is_format_one_with_three_tracks_at_480() -> None:
    fmt, division, tracks = read(writer.write(amazing_grace()))
    assert (fmt, division, len(tracks)) == (1, 480, 3)


def test_the_conductor_track_holds_title_meter_tempo_and_key() -> None:
    _, _, tracks = read(writer.write(amazing_grace()))
    events = {kind: payload for tick, kind, payload in tracks[0] if tick == 0}
    assert events["meta:03"] == b"Amazing Grace"
    assert events["meta:58"] == bytes([3, 2, 24, 8])
    assert int.from_bytes(events["meta:51"], "big") == 714286
    assert events["meta:59"] == bytes([1, 0])


@pytest.mark.parametrize(
    "key, expected",
    [
        (("A", "minor"), bytes([0, 1])),
        (("F", "major"), bytes([0xFF, 0])),
        (("D", "minor"), bytes([0xFF, 1])),
    ],
)
def test_the_key_signature_counts_flats_as_negative_and_marks_minor(
    build_score: Callable[..., Score], key: tuple[str, str], expected: bytes
) -> None:
    _, _, tracks = read(writer.write(build_score([(60, 0, 480, 0)], key=key)))
    assert [p for _, k, p in tracks[0] if k == "meta:59"] == [expected]


@pytest.mark.parametrize("meter, beat", [((4, 4), 2), ((6, 8), 3), ((2, 2), 1), ((3, 16), 4)])
def test_the_time_signature_stores_the_denominator_as_a_power_of_two(
    build_score: Callable[..., Score], meter: tuple[int, int], beat: int
) -> None:
    score = build_score([(60, 0, 480, 0)], time=TimeSignature(*meter))
    _, _, tracks = read(writer.write(score))
    assert [p for _, k, p in tracks[0] if k == "meta:58"] == [bytes([meter[0], beat, 24, 8])]


def test_the_melody_track_has_each_note_exactly() -> None:
    _, _, tracks = read(writer.write(amazing_grace()))
    notes = [(t, k, p[0]) for t, k, p in tracks[1] if k in ("on", "off")]
    assert notes[:2] == [(960, "on", 62), (1440, "off", 62)]
    assert notes[-2:] == [(5760, "on", 62), (7200, "off", 62)]
    assert len(notes) == 18
    assert {p[1] for _, k, p in tracks[1] if k == "on"} == {80}


def test_each_syllable_is_a_lyric_a_hyphen_continues_a_word_and_a_space_ends_it() -> None:
    _, _, tracks = read(writer.write(amazing_grace()))
    lyrics = [(t, p.decode()) for t, k, p in tracks[1] if k == "meta:05"]
    assert lyrics[:4] == [(960, "A-"), (1440, "maz-"), (2400, "ing "), (2880, "grace ")]
    assert len(lyrics) == 8


def test_a_lyric_comes_before_its_note_and_a_note_off_before_the_next_note_on() -> None:
    _, _, tracks = read(writer.write(amazing_grace()))
    at_1440 = [k for t, k, _ in tracks[1] if t == 1440]
    assert at_1440 == ["off", "meta:05", "on"]


def test_the_chord_track_names_each_chord_where_it_starts() -> None:
    _, _, tracks = read(writer.write(amazing_grace()))
    markers = [(t, p.decode()) for t, k, p in tracks[2] if k == "meta:06"]
    assert markers == [(0, "G"), (1440, "G"), (2880, "G/B"), (4320, "C"), (5760, "G")]


def test_every_track_ends_with_the_last_bar() -> None:
    _, _, tracks = read(writer.write(amazing_grace()))
    assert [events[-1] for events in tracks] == [(7200, "meta:2f", b"")] * 3


def test_a_single_syllable_word_ends_with_a_space(build_score: Callable[..., Score]) -> None:
    score = build_score([(60, 0, 480, 0)], (Syllable("la", 1),))
    _, _, tracks = read(writer.write(score))
    assert [p for _, k, p in tracks[1] if k == "meta:05"] == [b"la "]


def test_a_time_signature_with_more_than_255_beats_cannot_be_written(
    build_score: Callable[..., Score],
) -> None:
    with pytest.raises(ApplicationError) as caught:
        writer.write(build_score([(60, 0, 480, 0)], time=TimeSignature(256, 4)))
    assert caught.value.code == "SCORE_UNWRITABLE"


def test_the_same_score_gives_the_same_bytes() -> None:
    assert writer.write(amazing_grace()) == writer.write(amazing_grace())


def _band() -> tuple[Score, Arrangement]:
    piano = BandTrack("piano", 0, 4, (BandNote(0, 480, 60, 80), BandNote(480, 240, 64, 70)))
    drums = BandTrack("drums", 9, 0, (BandNote(0, 120, 36, 100),))
    return amazing_grace(), Arrangement(2**40 + 7, (piano, drums))


def test_a_band_file_is_format_one_with_the_conductor_then_every_part() -> None:
    score, arrangement = _band()
    fmt, division, tracks = read(writer.write_band(score, arrangement))
    assert (fmt, division, len(tracks)) == (1, 480, 3)


def test_the_band_conductor_keeps_the_song_data_and_the_seed() -> None:
    score, arrangement = _band()
    _, _, tracks = read(writer.write_band(score, arrangement))
    events = {kind: payload for tick, kind, payload in tracks[0] if tick == 0}
    assert events["meta:03"] == b"Amazing Grace"
    assert events["meta:58"] == bytes([3, 2, 24, 8])
    assert events["meta:01"] == f"seed {2**40 + 7}".encode()


def test_a_band_part_has_its_name_its_program_and_its_notes_on_its_channel() -> None:
    score, arrangement = _band()
    _, _, tracks = read(writer.write_band(score, arrangement))
    piano = tracks[1]
    assert (0, "meta:03", b"piano") in piano
    assert (0, "program", bytes([0, 4])) in piano
    assert [(t, k, p) for t, k, p in piano if k in ("on", "off")] == [
        (0, "on", bytes([60, 80])), (480, "off", bytes([60, 0])),
        (480, "on", bytes([64, 70])), (720, "off", bytes([64, 0])),
    ]  # fmt: skip


def test_the_drum_part_is_on_channel_ten_and_has_no_program_change() -> None:
    score, arrangement = _band()
    _, _, tracks = read(writer.write_band(score, arrangement))
    drums = tracks[2]
    assert (0, "on:9", bytes([36, 100])) in drums and (120, "off:9", bytes([36, 0])) in drums
    assert all(kind != "program" for _, kind, _ in drums)


def test_one_part_alone_is_a_file_of_its_own() -> None:
    score, arrangement = _band()
    _, _, tracks = read(writer.write_band(score, arrangement, ("drums",)))
    assert len(tracks) == 2 and (0, "meta:03", b"drums") in tracks[1]


def test_a_part_the_arrangement_lacks_or_no_part_at_all_is_refused() -> None:
    score, arrangement = _band()
    with pytest.raises(ValueError, match="no part 'bass'"):
        writer.write_band(score, arrangement, ("bass",))
    with pytest.raises(ValueError, match="at least one part"):
        writer.write_band(score, arrangement, ())


def test_a_band_file_is_the_same_bytes_every_time() -> None:
    score, arrangement = _band()
    assert writer.write_band(score, arrangement) == writer.write_band(score, arrangement)
