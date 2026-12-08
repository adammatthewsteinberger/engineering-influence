"""Cutting a song into the sections a model can set one at a time, and putting their notes back into the song."""

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.chord_span import ChordSpan
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.form_section import FormSection
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.note import Note
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.services.song_sections import SongSections

BAR, BEAT = 1920, 480
TIME = TimeSignature(4, 4)
VERSE = LyricSection(
    SectionLabel.VERSE, (LyricLine((LyricWord(("wa", "ter")), LyricWord(("runs",)))),)
)
CHORUS = LyricSection(
    SectionLabel.CHORUS, (LyricLine((LyricWord(("rain",)), LyricWord(("falls",)))),)
)
SHEET = LyricSheet("Rain Falls", (VERSE, CHORUS))


def span(bar: int, text: str, beats: int = 4, offset: int = 0) -> ChordSpan:
    return ChordSpan(ChordSymbol.parse(text), bar * BAR + offset * BEAT, Duration(beats * BEAT))


# intro (1 bar), verse (2 bars), chorus (1 bar), outro (1 bar)
HARMONY = Harmony(
    (
        FormSection(SectionLabel.INTRO, 1),
        FormSection(SectionLabel.VERSE, 2),
        FormSection(SectionLabel.CHORUS, 1),
        FormSection(SectionLabel.OUTRO, 1),
    ),
    (
        span(0, "C"),
        span(1, "Am"),
        span(2, "F", beats=2),
        span(2, "G", beats=2, offset=2),
        span(3, "C"),
        span(4, "C"),
    ),
)


def note(beat: float, beats: float = 1, syllable: int | None = None, pitch: str = "E4") -> Note:
    return Note(Pitch.parse(pitch), round(beat * BEAT), Duration(round(beats * BEAT)), syllable)


def test_the_sung_sections_are_paired_with_the_words_in_order_and_the_intro_and_outro_left_out() -> (
    None
):
    verse, chorus = SongSections().split(SHEET, HARMONY, TIME)
    assert (verse.number, verse.label, verse.start_tick, verse.ticks) == (
        1,
        SectionLabel.VERSE,
        BAR,
        2 * BAR,
    )
    assert (verse.first_syllable, verse.syllables) == (0, 3)
    assert (chorus.number, chorus.label, chorus.start_tick, chorus.ticks) == (
        2,
        SectionLabel.CHORUS,
        3 * BAR,
        BAR,
    )
    assert (chorus.first_syllable, chorus.syllables) == (3, 2)


def test_each_section_carries_its_own_words_and_its_chords_moved_to_start_at_its_first_bar() -> (
    None
):
    verse, chorus = SongSections().split(SHEET, HARMONY, TIME)
    assert verse.lyrics == LyricSheet("Rain Falls", (VERSE,))
    assert verse.harmony.form == (FormSection(SectionLabel.VERSE, 2),)
    assert [(c.chord.text, c.start_tick, c.duration.ticks) for c in verse.harmony.chords] == [
        ("Am", 0, BAR),
        ("F", BAR, 2 * BEAT),
        ("G", BAR + 2 * BEAT, 2 * BEAT),
    ]
    assert [(c.chord.text, c.start_tick) for c in chorus.harmony.chords] == [("C", 0)]


def test_a_chord_held_past_the_end_of_its_section_is_cut_at_the_section_line() -> None:
    held = Harmony(
        (FormSection(SectionLabel.VERSE, 1), FormSection(SectionLabel.CHORUS, 1)),
        (ChordSpan(ChordSymbol.parse("C"), 0, Duration(2 * BAR)),),
    )
    verse, chorus = SongSections().split(SHEET, held, TIME)
    assert [(c.start_tick, c.duration.ticks) for c in verse.harmony.chords] == [(0, BAR)]
    assert [(c.start_tick, c.duration.ticks) for c in chorus.harmony.chords] == [(0, BAR)]


def test_a_section_with_no_chord_of_its_own_keeps_the_one_sounding_at_its_start() -> None:
    long = Harmony(
        (FormSection(SectionLabel.VERSE, 1), FormSection(SectionLabel.CHORUS, 1)),
        (ChordSpan(ChordSymbol.parse("Am"), 0, Duration(2 * BAR)),),
    )
    chorus = SongSections().split(SHEET, long, TIME)[1]
    assert [(c.chord.text, c.start_tick, c.duration.ticks) for c in chorus.harmony.chords] == [
        ("Am", 0, BAR)
    ]


def test_a_song_whose_sung_sections_and_words_do_not_pair_up_is_refused() -> None:
    short = LyricSheet("Rain Falls", (VERSE,))
    with pytest.raises(ApplicationError) as refused:
        SongSections().split(short, HARMONY, TIME)
    assert refused.value.code == "ALBUM_SECTIONS_MISMATCH" and refused.value.http_status == 409
    assert (
        "2 sung sections" in refused.value.message and "1 section of words" in refused.value.message
    )


def test_a_sections_notes_are_moved_to_where_it_sits_in_the_song() -> None:
    chorus = SongSections().split(SHEET, HARMONY, TIME)[1]
    placed = SongSections().placed((note(0, syllable=0), note(1), note(2, syllable=1)), chorus)
    assert [(n.start_tick, n.syllable_index) for n in placed] == [
        (3 * BAR, 3),
        (3 * BAR + BEAT, None),
        (3 * BAR + 2 * BEAT, 4),
    ]


def test_notes_that_sing_the_section_once_in_order_inside_its_bars_have_no_problems() -> None:
    verse = SongSections().split(SHEET, HARMONY, TIME)[0]
    notes = (note(0, syllable=0), note(1, syllable=1), note(2, 2, syllable=2), note(4, 4))
    assert SongSections().problems(notes, verse) == ()


@pytest.mark.parametrize(
    ("notes", "problem"),
    [
        (
            (note(0, syllable=0), note(1, syllable=1)),
            "it sings 2 syllables and the section has 3; number them 0 to 2",
        ),
        (
            (note(0, syllable=0), note(1, syllable=2), note(2, syllable=1)),
            "the syllable numbers are out of order",
        ),
        (
            (note(0), note(1, syllable=0), note(2, syllable=1), note(3, syllable=2)),
            "the first note holds nothing",
        ),
        (
            (note(0, syllable=0), note(1, syllable=1), note(7, 2, syllable=2)),
            "it runs to beat 9 and the section ends at beat 8",
        ),
        (
            (note(0, 2, syllable=0), note(1, syllable=1), note(3, syllable=2)),
            "the notes at beats 0 and 1 overlap",
        ),
    ],
)
def test_notes_that_do_not_fit_the_section_name_the_problem(
    notes: tuple[Note, ...], problem: str
) -> None:
    verse = SongSections().split(SHEET, HARMONY, TIME)[0]
    assert any(problem in found for found in SongSections().problems(notes, verse))


BARITONE = VoiceProfile(
    VoicePart.BARITONE, Pitch.parse("G2"), Pitch.parse("E4"), Pitch.parse("A2"), Pitch.parse("D4")
)


def pitches(notes: tuple[Note, ...]) -> list[str]:
    return [n.pitch.name for n in notes]


def test_a_section_written_an_octave_above_the_voice_is_moved_down_into_it() -> None:
    written = (note(0, pitch="G3"), note(1, pitch="C4"), note(2, pitch="G4"))
    assert pitches(SongSections().voiced(written, BARITONE, None)) == ["G2", "C3", "G3"]


def test_a_section_written_an_octave_below_the_voice_is_moved_up_into_it() -> None:
    written = (note(0, pitch="E2"), note(1, pitch="C3"))
    assert pitches(SongSections().voiced(written, BARITONE, None)) == ["E3", "C4"]


def test_a_section_that_fits_as_written_is_kept_when_nothing_came_before() -> None:
    written = (note(0, pitch="C3"), note(1, pitch="E3"))
    assert SongSections().voiced(written, BARITONE, None) == written


def test_a_section_that_fits_two_ways_goes_where_it_runs_on_from_the_section_before() -> None:
    written = (note(0, pitch="C4"), note(1, pitch="A3"))
    assert pitches(SongSections().voiced(written, BARITONE, Pitch.parse("B2"))) == ["C3", "A2"]
    assert SongSections().voiced(written, BARITONE, Pitch.parse("B3")) == written


def test_a_note_no_single_octave_brings_into_the_voice_is_left_for_the_range_check() -> None:
    written = (note(0, pitch="C1"), note(1, pitch="C3"), note(2, pitch="C6"))
    assert SongSections().voiced(written, BARITONE, None) == written


def test_a_stray_note_above_the_voice_is_moved_down_an_octave_and_the_rest_left_as_written() -> (
    None
):
    written = (note(0, pitch="D3"), note(1, pitch="C4"), note(2, pitch="F4"), note(3, pitch="E3"))
    assert pitches(SongSections().voiced(written, BARITONE, None)) == ["D3", "C4", "F3", "E3"]


def test_a_stray_note_below_the_voice_is_moved_up_an_octave() -> None:
    written = (note(0, pitch="D4"), note(1, pitch="A2"), note(2, pitch="F2"))
    assert pitches(SongSections().voiced(written, BARITONE, None)) == ["D4", "A2", "F3"]


def test_an_octave_past_the_ends_of_midi_is_never_tried() -> None:
    high = VoiceProfile(VoicePart.SOPRANO, Pitch(110), Pitch(127), Pitch(112), Pitch(125))
    written = (note(0, pitch="G9"),)
    assert pitches(SongSections().voiced(written, high, None)) == ["G9"]


def test_moving_a_section_keeps_its_rhythm_and_syllables() -> None:
    written = (note(0, 2, syllable=0, pitch="G4"), note(2, 1, pitch="A4"))
    moved = SongSections().voiced(written, BARITONE, None)
    assert [(n.start_tick, n.duration, n.syllable_index) for n in moved] == [
        (n.start_tick, n.duration, n.syllable_index) for n in written
    ]


def test_a_section_with_no_notes_is_left_empty() -> None:
    assert SongSections().voiced((), BARITONE, Pitch.parse("C3")) == ()
