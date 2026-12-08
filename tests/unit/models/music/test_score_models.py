from dataclasses import replace

import pytest

from engineering_influence.models.music.chord_span import ChordSpan
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.form_section import FormSection
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.key_signature import KeySignature
from engineering_influence.models.music.note import Note
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.tempo import Tempo
from engineering_influence.models.music.time_signature import TimeSignature

BAR = 1920  # one 4/4 bar


def chord_span(start: int = 0, ticks: int = BAR, text: str = "C") -> ChordSpan:
    return ChordSpan(ChordSymbol.parse(text), start, Duration(ticks))


def note(start: int, ticks: int = 480, syllable: int | None = None, midi: int = 60) -> Note:
    return Note(Pitch(midi), start, Duration(ticks), syllable)


def harmony() -> Harmony:
    return Harmony(
        (FormSection(SectionLabel.VERSE, 1), FormSection(SectionLabel.CHORUS, 1)),
        (chord_span(0, BAR, "C"), chord_span(BAR, BAR, "G")),
    )


def score(**changes: object) -> Score:
    base = Score(
        "Rain",
        KeySignature("C", "major"),
        TimeSignature(4, 4),
        Tempo(120),
        harmony(),
        (Syllable("rain", 1), Syllable("falls", 1)),
        (note(0, 480, 0), note(480, 480), note(BAR, 480, 1)),
    )
    return replace(base, **changes)  # type: ignore[arg-type]


# FormSection


def test_a_form_section_has_a_label_and_bars() -> None:
    assert FormSection(SectionLabel.VERSE, 8).bars == 8


@pytest.mark.parametrize("bars", [0, -1, 1.5, True])
def test_a_form_section_lasts_whole_bars(bars: object) -> None:
    with pytest.raises(ValueError, match="bars"):
        FormSection(SectionLabel.VERSE, bars)  # type: ignore[arg-type]


def test_a_form_section_label_must_be_a_section_label() -> None:
    with pytest.raises(ValueError, match="SectionLabel"):
        FormSection("verse", 4)  # type: ignore[arg-type]


# ChordSpan


def test_a_chord_span_ends_where_its_duration_ends() -> None:
    assert chord_span(480, 960).end_tick == 1440


@pytest.mark.parametrize("start", [-1, 1.5, True])
def test_a_chord_span_starts_on_a_whole_tick(start: object) -> None:
    with pytest.raises(ValueError, match="starts"):
        ChordSpan(ChordSymbol("C"), start, Duration(480))  # type: ignore[arg-type]


@pytest.mark.parametrize("chord, duration", [("C", Duration(1)), (ChordSymbol("C"), 480)])
def test_a_chord_span_needs_a_chord_symbol_and_a_duration(chord: object, duration: object) -> None:
    with pytest.raises(ValueError, match="ChordSymbol"):
        ChordSpan(chord, 0, duration)  # type: ignore[arg-type]


# Harmony


def test_harmony_holds_a_form_and_chords() -> None:
    assert len(harmony().chords) == 2


def test_harmony_chords_may_leave_a_gap() -> None:
    Harmony((FormSection(SectionLabel.VERSE, 2),), (chord_span(0, 960), chord_span(BAR, BAR)))


@pytest.mark.parametrize("form", [(), ("verse",), [FormSection(SectionLabel.VERSE, 1)]])
def test_harmony_needs_a_form_of_sections(form: object) -> None:
    with pytest.raises(ValueError, match="form"):
        Harmony(form, (chord_span(),))  # type: ignore[arg-type]


@pytest.mark.parametrize("chords", [(), ("C",), [chord_span()]])
def test_harmony_needs_chord_spans(chords: object) -> None:
    with pytest.raises(ValueError, match="chords is"):
        Harmony((FormSection(SectionLabel.VERSE, 1),), chords)  # type: ignore[arg-type]


def test_harmony_chords_must_not_overlap() -> None:
    with pytest.raises(ValueError, match="overlap"):
        Harmony((FormSection(SectionLabel.VERSE, 2),), (chord_span(0, BAR), chord_span(960, 960)))


# Score


def test_a_score_knows_its_length() -> None:
    built = score()
    assert built.total_ticks == 2 * BAR
    assert built.seconds == pytest.approx(4.0)


def test_a_score_names_the_chord_at_a_tick() -> None:
    built = score()
    assert built.chord_at(0) == ChordSymbol("C")
    assert built.chord_at(BAR) == ChordSymbol("G")
    assert built.chord_at(2 * BAR) is None


def test_a_score_lists_its_sections_with_their_ticks() -> None:
    assert score().section_spans() == (
        (SectionLabel.VERSE, 0, BAR),
        (SectionLabel.CHORUS, BAR, 2 * BAR),
    )


def test_a_score_groups_the_notes_that_sing_each_syllable() -> None:
    first, held, second = score().notes
    assert score().groups() == ((first, held), (second,))


def test_a_score_centre_is_its_pitch_weighted_by_how_long_each_note_lasts() -> None:
    notes = (note(0, 1440, 0, midi=48), note(1440, 480, None, midi=60), note(BAR, 480, 1, midi=60))
    # (48 x 1440 + 60 x 480 + 60 x 480) / 2400
    assert score(notes=notes).centre == pytest.approx(52.8)


@pytest.mark.parametrize(("midi", "low"), [(59, True), (60, False), (67, False)])
def test_a_score_centred_below_middle_c_is_low(midi: int, low: bool) -> None:
    notes = (note(0, 480, 0, midi=midi), note(BAR, 480, 1, midi=midi))
    assert score(notes=notes).low is low


@pytest.mark.parametrize("title", ["", "  ", 3])
def test_a_score_needs_a_title(title: object) -> None:
    with pytest.raises(ValueError, match="title"):
        score(title=title)


@pytest.mark.parametrize("field", ["key", "time", "tempo", "harmony"])
def test_a_score_needs_a_key_time_tempo_and_harmony(field: str) -> None:
    with pytest.raises(ValueError, match="key, a time signature"):
        score(**{field: "x"})


@pytest.mark.parametrize("syllables", [(), ("rain",), [Syllable("a", 1)]])
def test_a_score_needs_syllables(syllables: object) -> None:
    with pytest.raises(ValueError, match="syllables"):
        score(syllables=syllables)


@pytest.mark.parametrize("notes", [(), ("C4",), [note(0, 480, 0)]])
def test_a_score_needs_notes(notes: object) -> None:
    with pytest.raises(ValueError, match="notes is"):
        score(notes=notes)


def test_notes_must_not_overlap() -> None:
    with pytest.raises(ValueError, match="overlap"):
        score(notes=(note(0, 960, 0), note(480, 480, 1)))


def test_notes_must_end_inside_the_form() -> None:
    with pytest.raises(ValueError, match="last bar"):
        score(notes=(note(0, 480, 0), note(2 * BAR - 240, 480, 1)))


def test_chords_must_end_inside_the_form() -> None:
    long = Harmony((FormSection(SectionLabel.VERSE, 1),), (chord_span(0, 2 * BAR),))
    with pytest.raises(ValueError, match="last bar"):
        score(harmony=long, notes=(note(0, 480, 0), note(480, 480, 1)))


def test_every_syllable_is_carried_once_in_order() -> None:
    with pytest.raises(ValueError, match="exactly one note"):
        score(notes=(note(0, 480, 1), note(480, 480, 0)))
    with pytest.raises(ValueError, match="exactly one note"):
        score(notes=(note(0, 480, 0),))


def test_the_first_note_carries_a_syllable() -> None:
    with pytest.raises(ValueError, match="exactly one note"):
        score(notes=(note(0), note(480, 480, 0), note(960, 480, 1)))
