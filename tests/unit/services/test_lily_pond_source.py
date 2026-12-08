from collections.abc import Callable

import pytest
from amazing_grace import amazing_grace

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.services.lily_pond_source import LilyPondSource
from engineering_influence.services.note_splitter import NoteSplitter
from engineering_influence.services.pitch_speller import PitchSpeller
from engineering_influence.services.word_grouper import WordGrouper

writer = LilyPondSource(NoteSplitter(), PitchSpeller(), WordGrouper())


def test_the_source_has_a_header_chords_a_staff_and_lyrics() -> None:
    text = writer.write(amazing_grace())
    assert text.startswith('\\version "2.24.0"')
    assert 'title = "Amazing Grace"' in text
    assert "\\key g \\major" in text and "\\time 3/4" in text and "\\tempo 4 = 84" in text
    assert "\\new ChordNames" in text and '\\new Voice = "melody"' in text
    assert '\\new Lyrics \\lyricsto "melody"' in text


def test_a_high_melody_keeps_the_plain_treble_clef() -> None:
    assert "\\clef" not in writer.write(amazing_grace())


def test_a_melody_centred_below_middle_c_is_written_in_the_treble_clef_with_an_8_below(
    build_score: Callable[..., Score],
) -> None:
    # Album run 19: every song was a baritone line on ledger lines under a plain treble staff.
    text = writer.write(build_score([(43, 0, 480, 0), (55, 480, 480, 1)]))
    assert '\\clef "treble_8"\n      \\key c \\major' in text
    # LilyPond takes the pitch as sung and prints it an octave up, so the note text does not change
    assert "g,4 g4 |" in text.replace("r2 ", "")


def test_the_staff_has_one_row_per_bar_with_a_rest_before_the_pickup() -> None:
    text = writer.write(amazing_grace())
    assert '\\mark "Verse" r2 d\'4 |' in text
    assert "g'2 b'8( g'8) |" in text
    assert "d'2. |" in text


def test_chords_are_in_chord_mode_with_a_slash_bass() -> None:
    assert "g2. g2. g2./+b c2. g2." in writer.write(amazing_grace())


def test_a_word_is_joined_by_hyphens_and_a_held_syllable_ends_in_an_extender() -> None:
    assert '"A" -- "maz" -- "ing" __ "grace" "how"' in writer.write(amazing_grace())


def test_a_held_syllable_inside_a_word_gets_a_hyphen_not_an_extender(
    build_score: Callable[..., Score],
) -> None:
    syllables = (Syllable("wa", 1), Syllable("ter", 0, starts_word=False))
    score = build_score([(60, 0, 480, 0), (62, 480, 480, None), (64, 960, 480, 1)], syllables)
    assert '"wa" -- "ter"' in writer.write(score)
    assert "__" not in writer.write(score)


@pytest.mark.parametrize(
    "midi, key, expected",
    [
        (70, ("F", "major"), "bes'4"),
        (61, ("G", "major"), "cis'4"),
        (36, ("C", "major"), "c,4"),
        (48, ("C", "major"), "c4"),
        (24, ("C", "major"), "c,,4"),
        (67, ("G", "minor"), "g'4"),
        (66, ("G", "minor"), "fis'4"),
        (65, ("F#", "major"), "eis'4"),
        (71, ("Gb", "major"), "ces''4"),
        (69, ("A#", "minor"), "gisis'4"),
    ],
)
def test_pitches_are_spelled_by_key_with_octave_marks(
    build_score: Callable[..., Score], midi: int, key: tuple[str, str], expected: str
) -> None:
    assert expected in writer.write(build_score([(midi, 0, 480, 0)], key=key))


def test_a_flat_and_a_sharp_and_a_minor_key_name_the_tonic(
    build_score: Callable[..., Score],
) -> None:
    note = [(60, 0, 480, 0)]
    assert "\\key bes \\major" in writer.write(build_score(note, key=("Bb", "major")))
    assert "\\key fis \\minor" in writer.write(build_score(note, key=("F#", "minor")))


def test_a_note_over_a_barline_is_tied(build_score: Callable[..., Score]) -> None:
    text = writer.write(build_score([(60, 1440, 960, 0)]))
    assert "c'4~ |" in text


def test_a_slur_that_ends_on_a_tied_note_closes_before_the_tie(
    build_score: Callable[..., Score],
) -> None:
    text = writer.write(build_score([(60, 0, 480, 0), (62, 1440, 960, None)]))
    assert "c'4( " in text
    assert "d'4~ |" in text
    assert "d'4) r2. |" in text


def test_chords_with_a_gap_a_long_span_and_every_quality(build_score: Callable[..., Score]) -> None:
    chords = [
        ("Am7", 480, 1440), ("G6", 1920, 960), ("Dm7b5", 2880, 480), ("Cadd9", 3360, 480),
    ]  # fmt: skip
    text = writer.write(
        build_score([(60, 0, 480, 0)], chords=chords, form=[(SectionLabel.VERSE, 2)])
    )
    assert "s4 a2.:m7 g2:6 d4:m7.5- c4:3.5.9" in text
    long = writer.write(
        build_score([(60, 0, 480, 0)], chords=[("C", 0, 3840)], form=[(SectionLabel.VERSE, 2)])
    )
    assert "c1 s1" in long


def test_quotes_and_backslashes_in_the_title_and_lyrics_are_escaped(
    build_score: Callable[..., Score],
) -> None:
    score = build_score([(60, 0, 480, 0)], (Syllable('a"b\\c', 1),))
    object.__setattr__(score, "title", 'My "Song"')
    text = writer.write(score)
    assert 'title = "My \\"Song\\""' in text
    assert '"a\\"b\\\\c"' in text


def test_a_length_off_the_grid_is_refused(build_score: Callable[..., Score]) -> None:
    with pytest.raises(ApplicationError) as caught:
        writer.write(build_score([(60, 0, 100, 0)]))
    assert caught.value.code == "SCORE_UNWRITABLE"


def test_the_same_score_gives_the_same_text() -> None:
    assert writer.write(amazing_grace()) == writer.write(amazing_grace())
