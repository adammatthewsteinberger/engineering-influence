import xml.etree.ElementTree as ET
from collections.abc import Callable

import pytest
from amazing_grace import amazing_grace

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.services.music_xml_writer import MusicXmlWriter
from engineering_influence.services.note_splitter import NoteSplitter
from engineering_influence.services.pitch_speller import PitchSpeller

writer = MusicXmlWriter(NoteSplitter(), PitchSpeller())


def parse(score: Score) -> ET.Element:
    return ET.fromstring(writer.write(score).split("\n", 2)[2])  # past the xml and doctype lines


def notes(root: ET.Element) -> list[ET.Element]:
    return root.findall(".//note")


def test_the_document_is_one_part_with_a_measure_per_bar() -> None:
    text = writer.write(amazing_grace())
    assert text.startswith('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE score-partwise')
    root = parse(amazing_grace())
    assert root.get("version") == "4.0"
    assert [m.get("number") for m in root.findall(".//measure")] == ["1", "2", "3", "4", "5"]
    assert root.findtext(".//work-title") == "Amazing Grace"


def test_the_first_measure_sets_divisions_key_meter_clef_and_tempo() -> None:
    first = parse(amazing_grace()).find(".//measure")
    assert first is not None
    assert first.findtext("attributes/divisions") == "480"
    assert first.findtext("attributes/key/fifths") == "1"
    assert first.findtext("attributes/key/mode") == "major"
    assert first.findtext("attributes/time/beats") == "3"
    assert first.findtext("attributes/time/beat-type") == "4"
    assert first.findtext("attributes/clef/sign") == "G"
    assert first.findtext(".//per-minute") == "84"

    assert first.find("attributes/clef/clef-octave-change") is None


def test_a_melody_centred_below_middle_c_gets_a_clef_an_octave_down(
    build_score: Callable[..., Score],
) -> None:
    root = parse(build_score([(43, 0, 480, 0), (55, 480, 480, 1)]))
    assert root.findtext(".//attributes/clef/clef-octave-change") == "-1"
    # the pitch stays as sung: the clef, not the note, moves it up an octave on the page
    assert root.findtext(".//note/pitch/octave") == "2"


def test_a_note_is_spelled_with_its_duration_type_and_lyric() -> None:
    rest, pickup, maz, *_ = notes(parse(amazing_grace()))
    assert rest.find("rest") is not None and rest.findtext("type") == "half"
    assert (pickup.findtext("pitch/step"), pickup.findtext("pitch/octave")) == ("D", "4")
    assert pickup.findtext("lyric/syllabic") == "begin"
    assert pickup.findtext("lyric/text") == "A"
    assert maz.findtext("duration") == "960"


def test_chords_come_before_the_note_they_start() -> None:
    first = parse(amazing_grace()).find(".//measure/harmony")
    assert first is not None
    assert first.findtext("root/root-step") == "G"
    assert first.find("kind") is not None
    third = parse(amazing_grace()).findall(".//harmony")[2]
    assert third.findtext("bass/bass-step") == "B"


def test_a_chord_that_starts_inside_a_note_carries_an_offset(
    build_score: Callable[..., Score],
) -> None:
    score = build_score([(60, 0, 960, 0)], chords=[("C", 0, 240), ("G", 240, 1680)])
    harmony = parse(score).findall(".//harmony")
    assert [h.findtext("offset") for h in harmony] == [None, "240"]


@pytest.mark.parametrize(
    "chord, kind, alter",
    [
        ("F#m7", "minor-seventh", "1"),
        ("Bbmaj7", "major-seventh", "-1"),
        ("Cadd9", "major", None),
        ("Dm7b5", "half-diminished", None),
    ],
)
def test_a_chord_symbol_becomes_a_root_a_kind_and_an_alter(
    build_score: Callable[..., Score], chord: str, kind: str, alter: str | None
) -> None:
    harmony = parse(build_score([(60, 0, 480, 0)], chords=[(chord, 0, 1920)])).find(".//harmony")
    assert harmony is not None
    assert harmony.findtext("kind") == kind
    assert harmony.findtext("root/root-alter") == alter
    assert (harmony.find("degree") is not None) == chord.endswith("add9")


def test_a_flat_key_spells_black_keys_with_flats(build_score: Callable[..., Score]) -> None:
    score = build_score([(70, 0, 480, 0)], key=("F", "major"))
    note = notes(parse(score))[0]
    assert (
        note.findtext("pitch/step"),
        note.findtext("pitch/alter"),
        note.findtext("pitch/octave"),
    ) == ("B", "-1", "4")


def test_a_minor_key_and_a_dotted_note(build_score: Callable[..., Score]) -> None:
    root = parse(build_score([(69, 0, 720, 0)], key=("A", "minor")))
    assert root.findtext(".//key/mode") == "minor"
    note = notes(root)[0]
    assert (note.findtext("type"), len(note.findall("dot"))) == ("quarter", 1)


def test_a_note_over_a_barline_is_two_tied_notes(build_score: Callable[..., Score]) -> None:
    first, second = [
        n for n in notes(parse(build_score([(60, 1440, 960, 0)]))) if n.find("pitch") is not None
    ]
    assert [t.get("type") for t in first.findall("tie")] == ["start"]
    assert [t.get("type") for t in second.findall("tie")] == ["stop"]
    assert first.find("notations/tied") is not None and second.find("notations/tied") is not None
    assert second.find("lyric") is None


def test_a_note_that_both_receives_and_gives_a_tie_lists_stop_then_start(
    build_score: Callable[..., Score],
) -> None:
    pieces = [
        n for n in notes(parse(build_score([(60, 1440, 3840, 0)]))) if n.find("pitch") is not None
    ]
    middle = pieces[1]
    assert [t.get("type") for t in middle.findall("tie")] == ["stop", "start"]


def test_syllables_are_begin_middle_end_or_single(build_score: Callable[..., Score]) -> None:
    syllables = (
        Syllable("beau", 1),
        Syllable("ti", 0, starts_word=False),
        Syllable("ful", 0, starts_word=False),
        Syllable("day", 1),
    )
    score = build_score(
        [(60, 0, 480, 0), (62, 480, 480, 1), (64, 960, 480, 2), (65, 1440, 480, 3)], syllables
    )
    assert [n.findtext("lyric/syllabic") for n in notes(parse(score))[:4]] == [
        "begin",
        "middle",
        "end",
        "single",
    ]


def test_a_held_syllable_is_a_slur_with_an_extender_when_the_word_ends(
    build_score: Callable[..., Score],
) -> None:
    score = build_score(
        [(60, 0, 480, 0), (62, 480, 480, None), (64, 960, 480, None)], (Syllable("la", 1),)
    )
    first, middle, last, *_ = notes(parse(score))
    assert first.find("notations/slur").get("type") == "start"  # type: ignore[union-attr]
    assert first.find("lyric/extend").get("type") == "start"  # type: ignore[union-attr]
    assert middle.find("notations") is None and middle.find("lyric") is None
    assert last.find("notations/slur").get("type") == "stop"  # type: ignore[union-attr]
    assert last.find("lyric/extend").get("type") == "stop"  # type: ignore[union-attr]


def test_a_held_syllable_that_is_not_the_end_of_a_word_has_no_extender(
    build_score: Callable[..., Score],
) -> None:
    syllables = (Syllable("wa", 1), Syllable("ter", 0, starts_word=False))
    score = build_score([(60, 0, 480, 0), (62, 480, 480, None), (64, 960, 480, 1)], syllables)
    first, held, last, *_ = notes(parse(score))
    assert first.find("lyric/extend") is None
    assert held.find("lyric") is None and held.find("notations/slur") is not None
    assert last.findtext("lyric/syllabic") == "end"


def test_sections_are_rehearsal_marks(build_score: Callable[..., Score]) -> None:
    score = build_score(
        [(60, 0, 480, 0)], form=[(SectionLabel.VERSE, 1), (SectionLabel.PRE_CHORUS, 1)]
    )
    assert [r.text for r in parse(score).findall(".//rehearsal")] == ["Verse", "Pre chorus"]


def test_text_is_escaped(build_score: Callable[..., Score]) -> None:
    score = build_score([(60, 0, 480, 0)], (Syllable("a&<b>", 1),))
    object.__setattr__(score, "title", 'A & "B" <c>')
    root = parse(score)
    assert root.findtext(".//work-title") == 'A & "B" <c>'
    assert root.findtext(".//lyric/text") == "a&<b>"


def test_a_length_off_the_grid_is_refused(build_score: Callable[..., Score]) -> None:
    with pytest.raises(ApplicationError) as caught:
        writer.write(build_score([(60, 0, 100, 0)]))
    assert caught.value.code == "SCORE_UNWRITABLE"


def test_the_same_score_gives_the_same_text() -> None:
    assert writer.write(amazing_grace()) == writer.write(amazing_grace())
