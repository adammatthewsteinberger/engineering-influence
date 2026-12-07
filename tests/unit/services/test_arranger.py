"""Arranger: a score and a genre become the band's parts, the same every time for one seed."""

from collections.abc import Callable
from dataclasses import replace
from itertools import pairwise

import pytest
from amazing_grace import amazing_grace

from engineering_influence.models.music.arrangement import Arrangement
from engineering_influence.models.music.band_note import BandNote
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.arranger import Arranger
from engineering_influence.services.drum_grooves import DrumGrooves

arranger = Arranger(DrumGrooves())
POP = GenreProfile(
    name="pop", title="Pop", forms=((SectionLabel.VERSE, SectionLabel.CHORUS),),
    min_seconds=150, max_seconds=210, first_chorus_min=30, first_chorus_max=50,
    tempo_min=90, tempo_max=128, meters=("4/4",), harmony_style="functional", max_borrowed=2,
    step_inertia=0.02, max_mean_interval=4.0, hook_low=5, hook_high=7, swing=0.0,
    instrumentation=(0, 25, 33, 88), drum_groove="backbeat", voice_styles=("clean",), singalong=False,
)  # fmt: skip


def song(
    build_score: Callable[..., Score],
    bars: int = 4,
    time: TimeSignature | None = None,
    **more: object,
) -> Score:
    meter = time or TimeSignature(4, 4)
    return build_score(
        ((60, 0, 480, 0), (62, (bars - 1) * meter.ticks_per_bar, 480, 1)), time=time, **more
    )


def pitches(arrangement: Arrangement, part: str) -> list[int]:
    return [n.pitch for n in arrangement.track(part).notes]


def test_one_seed_gives_one_arrangement() -> None:
    assert arranger.arrange(amazing_grace(), POP, 7) == arranger.arrange(amazing_grace(), POP, 7)


def test_another_seed_plays_the_same_notes_a_little_differently() -> None:
    one, two = arranger.arrange(amazing_grace(), POP, 1), arranger.arrange(amazing_grace(), POP, 2)
    assert one != two and one.parts == two.parts
    assert sorted(pitches(one, "piano")) == sorted(
        pitches(two, "piano")
    )  # a chord's notes may reorder by a tick
    assert [n.start_tick for n in one.track("piano").notes] != [
        n.start_tick for n in two.track("piano").notes
    ]


def test_the_parts_follow_the_genre_instruments_then_the_drums() -> None:
    arrangement = arranger.arrange(amazing_grace(), POP, 7)
    assert arrangement.parts == ("piano", "guitar", "bass", "synth_pad", "drums")
    assert [t.channel for t in arrangement.tracks] == [0, 1, 2, 3, 9]
    assert [t.program for t in arrangement.tracks] == [0, 25, 33, 88, 0]


def test_a_second_instrument_of_one_family_is_numbered() -> None:
    arrangement = arranger.arrange(amazing_grace(), replace(POP, instrumentation=(0, 1, 4)), 7)
    assert arrangement.parts[:3] == ("piano", "piano_2", "piano_3")


def test_the_channels_skip_the_drum_channel() -> None:
    arrangement = arranger.arrange(amazing_grace(), replace(POP, instrumentation=(0,) * 15), 7)
    assert [t.channel for t in arrangement.tracks[:15]] == [*range(9), *range(10, 16)]


def test_a_genre_with_no_bass_instrument_has_no_bass_part() -> None:
    assert (
        "bass"
        not in arranger.arrange(amazing_grace(), replace(POP, instrumentation=(0, 25)), 7).parts
    )


def test_a_groove_of_none_has_no_drum_part() -> None:
    assert (
        "drums" not in arranger.arrange(amazing_grace(), replace(POP, drum_groove="none"), 7).parts
    )


def test_the_drums_play_the_groove_every_bar_on_the_drum_channel() -> None:
    song_ = amazing_grace()
    drums = arranger.arrange(song_, POP, 7).track("drums")
    bars = song_.total_ticks // song_.time.ticks_per_bar
    assert drums.channel == 9
    assert len(drums.notes) == bars * len(DrumGrooves().hits("backbeat", song_.time))
    assert {n.pitch for n in drums.notes} == {36, 38, 42}


def test_the_bass_plays_the_chord_root_low_and_the_slash_bass_when_there_is_one() -> None:
    bass = pitches(arranger.arrange(amazing_grace(), POP, 7), "bass")
    assert all(28 <= p <= 39 for p in bass)
    assert bass[0] % 12 == 7  # G at the start
    chord_bars = [
        n
        for n in arranger.arrange(amazing_grace(), POP, 7).track("bass").notes
        if 2890 <= n.start_tick < 4300
    ]
    assert {n.pitch % 12 for n in chord_bars} == {11, 2}  # G/B: the B, then the chord's fifth (D)


def test_the_bass_walks_root_then_fifth_each_beat_of_a_chord() -> None:
    bass = pitches(arranger.arrange(amazing_grace(), POP, 7), "bass")
    assert [p % 12 for p in bass[:3]] == [7, 2, 7]  # G, D, G on the three beats


def test_a_comping_instrument_plays_the_chord_tones_on_every_beat() -> None:
    piano = arranger.arrange(amazing_grace(), POP, 7).track("piano")
    first = [n for n in piano.notes if n.start_tick < 100]
    assert {n.pitch % 12 for n in first} == {7, 11, 2}  # G B D
    assert all(48 <= n.pitch <= 83 for n in first)


def test_a_guitar_arpeggiates_the_chord_on_eighths() -> None:
    guitar = arranger.arrange(amazing_grace(), POP, 7).track("guitar")
    first_bar = [n.pitch % 12 for n in guitar.notes if n.start_tick < 1400]
    assert first_bar == [7, 11, 2, 7, 11, 2]  # G B D G B D across six eighths


def test_a_pad_holds_the_whole_chord_for_the_whole_span() -> None:
    pad = arranger.arrange(amazing_grace(), POP, 7).track("synth_pad")
    first = [n for n in pad.notes if n.start_tick < 100]
    assert len(first) == 3 and all(n.duration_ticks > 1300 for n in first)


@pytest.mark.parametrize(
    ("chord", "expected"),
    [
        ("C", {0, 4, 7}),
        ("Am7", {9, 0, 4, 7}),
        ("Gsus4", {7, 0, 2}),
        ("Bm7b5", {11, 2, 5, 9}),
        ("C9", {0, 4, 7, 10, 2}),
        ("D5", {2, 9}),
    ],
)
def test_every_chord_quality_is_voiced_from_its_intervals(
    build_score: Callable[..., Score], chord: str, expected: set[int]
) -> None:
    score = song(build_score, chords=[(chord, 0, 1920 * 2)])
    held = replace(POP, instrumentation=(88,), drum_groove="none")
    pad = arranger.arrange(score, held, 7).track("synth_pad")
    assert {n.pitch % 12 for n in pad.notes} == expected


def test_a_voicing_is_written_for_every_quality_a_chord_symbol_allows() -> None:
    assert set(Arranger.INTERVALS) == set(ChordSymbol.QUALITIES)


def test_a_chorus_is_played_harder_than_a_verse(build_score: Callable[..., Score]) -> None:
    score = build_score(
        ((60, 0, 480, 0),), form=[(SectionLabel.VERSE, 8), (SectionLabel.CHORUS, 8)]
    )
    drums = arranger.arrange(score, POP, 7).track("drums").notes
    half = score.total_ticks // 2
    verse = [n.velocity for n in drums if n.pitch == 38 and n.start_tick < half]
    chorus = [n.velocity for n in drums if n.pitch == 38 and n.start_tick >= half]
    assert sum(chorus) / len(chorus) > sum(verse) / len(verse)


def test_full_swing_delays_the_off_beat_eighths_by_a_third_of_the_gap(
    build_score: Callable[..., Score],
) -> None:
    score = song(build_score)
    straight = arranger.arrange(score, POP, 7).track("drums").notes
    swung = arranger.arrange(score, replace(POP, swing=1.0), 7).track("drums").notes
    off_beats = [n for n in swung if n.pitch == 42 and 200 < n.start_tick % 480 < 400]
    assert off_beats and all(280 <= n.start_tick % 480 <= 360 for n in off_beats)
    assert all(
        200 <= n.start_tick % 480 <= 280
        for n in straight
        if n.pitch == 42 and 200 < n.start_tick % 480 < 400
    )


def test_compound_meters_are_not_swung_again(build_score: Callable[..., Score]) -> None:
    score = song(build_score, time=TimeSignature(6, 8))
    swung = arranger.arrange(score, replace(POP, swing=1.0), 7).track("drums").notes
    assert all(abs(n.start_tick % 240 - 0) <= 6 or n.start_tick % 240 >= 234 for n in swung)


@pytest.mark.parametrize(
    "time",
    [
        TimeSignature(4, 4),
        TimeSignature(3, 4),
        TimeSignature(6, 8),
        TimeSignature(12, 8),
        TimeSignature(5, 4),
    ],
)
@pytest.mark.parametrize("groove", GenreProfile.GROOVES)
def test_every_note_is_legal_and_inside_the_song(
    build_score: Callable[..., Score], time: TimeSignature, groove: str
) -> None:
    score = song(build_score, time=time)
    profile = replace(
        POP, drum_groove=groove, swing=0.5, instrumentation=(0, 16, 25, 33, 48, 65, 88)
    )
    for track in arranger.arrange(score, profile, 12345).tracks:
        for note in track.notes:
            assert 0 <= note.start_tick < score.total_ticks
            assert note.end_tick <= score.total_ticks
            assert 0 <= note.pitch <= 127 and 1 <= note.velocity <= 127


def test_a_note_that_would_drift_past_the_end_is_cut_short(
    build_score: Callable[..., Score],
) -> None:
    score = song(build_score, bars=2)
    tracks = arranger.arrange(score, replace(POP, swing=1.0), 99).tracks
    assert max(n.end_tick for t in tracks for n in t.notes) <= score.total_ticks


@pytest.mark.parametrize(
    ("chord", "tones"),
    [
        ("G/B", {7, 11, 2}),
        ("Bdim", {11, 2, 5}),
        ("Bm7b5", {11, 2, 5, 9}),
        ("Caug", {0, 4, 8}),
        ("C", {0, 4, 7}),
        ("Gsus4", {7, 0, 2}),
    ],
)
def test_every_bass_note_is_a_tone_of_its_chord(
    build_score: Callable[..., Score], chord: str, tones: set[int]
) -> None:
    score = song(build_score, chords=[(chord, 0, 1920 * 2)])
    bass = arranger.arrange(score, replace(POP, instrumentation=(33,)), 7).track("bass")
    assert {n.pitch % 12 for n in bass.notes} <= tones


@pytest.mark.parametrize("groove", GenreProfile.GROOVES)
def test_no_part_plays_one_pitch_twice_at_once_even_when_swing_delays_a_note(
    build_score: Callable[..., Score], groove: str
) -> None:
    score = song(
        build_score,
        chords=[
            ("C", 0, 1920),
            ("Em", 1920, 1920),
            ("C", 3840, 60),
            ("Em", 3900, 60),
            ("C", 3960, 3720),
        ],
    )
    profile = replace(POP, drum_groove=groove, swing=1.0, instrumentation=(0, 16, 25, 33, 88))
    for track in arranger.arrange(score, profile, 3).tracks:
        notes = sorted(track.notes, key=lambda n: (n.pitch, n.start_tick))
        for before, after in pairwise(notes):
            assert before.pitch != after.pitch or before.end_tick <= after.start_tick


def test_a_second_strike_of_a_pitch_at_the_same_tick_is_dropped_and_an_earlier_note_is_cut() -> (
    None
):
    first, again, later = (
        BandNote(0, 480, 60, 80),
        BandNote(0, 240, 60, 90),
        BandNote(240, 480, 60, 70),
    )
    assert Arranger._unoverlapped([first, again]) == [first]
    assert Arranger._unoverlapped([first, later]) == [BandNote(0, 240, 60, 80), later]
