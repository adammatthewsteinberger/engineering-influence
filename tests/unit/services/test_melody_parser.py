import json

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.services.json_object_reader import JsonObjectReader
from engineering_influence.services.melody_parser import MelodyParser

parser = MelodyParser(JsonObjectReader())


def reply(*notes: object) -> str:
    return json.dumps({"notes": list(notes)})


def refused(text: str) -> str:
    with pytest.raises(ApplicationError) as caught:
        parser.parse(text)
    assert caught.value.code == "MELODY_UNPARSEABLE"
    assert caught.value.http_status == 422
    return caught.value.message


def test_a_melody_is_read_in_ticks() -> None:
    notes = parser.parse(
        reply(
            {"pitch": "E4", "start": 0, "beats": 1.5, "syllable": 0},
            {"pitch": "G4", "start": 1.5, "beats": 0.5, "syllable": None},
            {"pitch": "bb3", "start": 2, "beats": 2, "syllable": 1},
        )
    )
    assert [(n.pitch.midi, n.start_tick, n.duration.ticks, n.syllable_index) for n in notes] == [
        (64, 0, 720, 0),
        (67, 720, 240, None),
        (58, 960, 960, 1),
    ]


def test_a_reply_with_no_json_is_refused() -> None:
    assert "no JSON object" in refused("sorry")


@pytest.mark.parametrize("notes", [None, []])
def test_a_melody_needs_notes(notes: object) -> None:
    assert "no notes" in refused(json.dumps({"notes": notes}))


def test_a_note_is_an_object() -> None:
    assert "note 2 is not an object" in refused(
        reply({"pitch": "C4", "start": 0, "beats": 1, "syllable": 0}, "C4")
    )


@pytest.mark.parametrize(
    "note, message",
    [
        ({"pitch": "H4", "start": 0, "beats": 1, "syllable": 0}, "not a pitch name"),
        ({"start": 0, "beats": 1, "syllable": 0}, "not a pitch name"),
        ({"pitch": "C4", "beats": 1, "syllable": 0}, "start is a number of beats"),
        ({"pitch": "C4", "start": True, "beats": 1, "syllable": 0}, "start is a number"),
        ({"pitch": "C4", "start": "0", "beats": 1, "syllable": 0}, "start is a number"),
        ({"pitch": "C4", "start": 0, "syllable": 0}, "beats is a number of beats"),
        ({"pitch": "C4", "start": 0, "beats": 0, "syllable": 0}, "positive"),
        ({"pitch": "C4", "start": -1, "beats": 1, "syllable": 0}, "from 0"),
        ({"pitch": "C4", "start": 0, "beats": 1, "syllable": 1.5}, "syllable index"),
        ({"pitch": "C4", "start": 0, "beats": 1, "syllable": -1}, "syllable index"),
    ],
)
def test_a_bad_note_is_refused_with_its_number(note: dict[str, object], message: str) -> None:
    assert "note 1: " in refused(reply(note))
    assert message in refused(reply(note))


@pytest.mark.parametrize("literal", ["NaN", "1e999"])
def test_a_beat_count_that_is_not_finite_is_refused(literal: str) -> None:
    text = '{"notes": [{"pitch": "C4", "start": ' + literal + ', "beats": 1, "syllable": 0}]}'
    assert "note 1" in refused(text)


@pytest.mark.parametrize("step", [0.33, 0.17, 1 / 7])
def test_notes_that_touch_in_beats_touch_in_ticks(step: float) -> None:
    notes = parser.parse(
        reply(*({"pitch": "C4", "start": n * step, "beats": step, "syllable": n} for n in range(3)))
    )
    assert [a.end_tick for a in notes[:-1]] == [b.start_tick for b in notes[1:]]


def test_pitches_may_use_flat_and_sharp_signs() -> None:
    notes = parser.parse(
        reply(
            {"pitch": "B♭3", "start": 0, "beats": 1, "syllable": 0},
            {"pitch": "F♯4", "start": 1, "beats": 1, "syllable": 1},
        )
    )
    assert [n.pitch.midi for n in notes] == [58, 66]


def test_a_list_of_pitches_is_read_in_order() -> None:
    read = MelodyParser(JsonObjectReader()).pitches('{"pitches": ["C3", "E♭3", "F#3"]}')
    assert [pitch.midi for pitch in read] == [48, 51, 54]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("no json here", "the melody cannot be read"),
        ('{"pitches": []}', "the melody has no pitches"),
        ('{"notes": [{"pitch": "C3"}]}', "the melody has no pitches"),
        ('{"pitches": ["C3", 60]}', "pitch 2 is not a pitch name"),
        ('{"pitches": ["C3", "H3"]}', "pitch 2:"),
    ],
)
def test_a_pitch_list_that_cannot_be_read_is_refused_with_the_reason(
    text: str, message: str
) -> None:
    with pytest.raises(ApplicationError) as refused:
        MelodyParser(JsonObjectReader()).pitches(text)
    assert refused.value.code == "MELODY_UNPARSEABLE" and message in refused.value.message
