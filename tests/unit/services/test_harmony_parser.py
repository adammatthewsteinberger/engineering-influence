import json

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.harmony_parser import HarmonyParser
from engineering_influence.services.json_object_reader import JsonObjectReader
from engineering_influence.services.section_label_reader import SectionLabelReader

parser = HarmonyParser(JsonObjectReader(), SectionLabelReader())
FOUR_FOUR = TimeSignature(4, 4)


def reply(*sections: object) -> str:
    return json.dumps({"sections": list(sections)})


def refused(text: str, time: TimeSignature = FOUR_FOUR) -> str:
    with pytest.raises(ApplicationError) as caught:
        parser.parse(text, time)
    assert caught.value.code == "HARMONY_UNPARSEABLE"
    assert caught.value.http_status == 422
    return caught.value.message


def test_a_harmony_is_read_with_the_chords_placed_in_each_bar() -> None:
    harmony = parser.parse(
        reply(
            {"label": "Verse 1", "bars": [["C"], ["G", "Am7/G"]]},
            {"label": "hook", "bars": ["F"]},
        ),
        FOUR_FOUR,
    )
    assert [(s.label, s.bars) for s in harmony.form] == [
        (SectionLabel.VERSE, 2),
        (SectionLabel.CHORUS, 1),
    ]
    assert [(c.chord.text, c.start_tick, c.duration.ticks) for c in harmony.chords] == [
        ("C", 0, 1920),
        ("G", 1920, 960),
        ("Am7/G", 2880, 960),
        ("F", 3840, 1920),
    ]


def test_chords_share_a_compound_bar_evenly() -> None:
    harmony = parser.parse(reply({"label": "verse", "bars": [["C", "G"]]}), TimeSignature(6, 8))
    assert [c.duration.ticks for c in harmony.chords] == [720, 720]
    assert harmony.chords[0].chord == ChordSymbol("C")


def test_a_reply_with_no_json_is_refused() -> None:
    assert "no JSON object" in refused("sorry")


def test_a_reply_with_no_sections_is_refused() -> None:
    assert "no sections" in refused('{"sections": []}')


@pytest.mark.parametrize("section", ["verse", {"bars": ["C"]}, {"label": 3, "bars": ["C"]}])
def test_a_section_needs_a_text_label(section: object) -> None:
    assert "text label" in refused(reply(section))


def test_an_unknown_section_label_is_refused() -> None:
    assert "not a section label" in refused(reply({"label": "solo", "bars": ["C"]}))


@pytest.mark.parametrize("bars", [None, [], "C"])
def test_a_section_needs_bars(bars: object) -> None:
    assert "verse section has no bars" in refused(reply({"label": "verse", "bars": bars}))


@pytest.mark.parametrize("bar", [3, [], [3], None])
def test_a_bar_is_a_chord_or_a_list_of_chords(bar: object) -> None:
    assert "chord or a list of chords" in refused(reply({"label": "verse", "bars": [bar]}))


def test_chords_that_cannot_share_a_bar_evenly_are_refused() -> None:
    chords = ["C", "G", "Am", "F", "C", "G", "Am"]
    assert "cannot share a bar" in refused(reply({"label": "verse", "bars": [chords]}))


def test_a_chord_the_lead_sheet_does_not_use_is_refused() -> None:
    assert "not a chord" in refused(reply({"label": "verse", "bars": ["H#"]}))


def test_chords_may_use_flat_and_sharp_signs_and_a_lowercase_root() -> None:
    harmony = parser.parse(
        reply({"label": "verse", "bars": [["B♭m", "E♭"], ["F♯m7", "cm"], ["d♭/A♭"]]}), FOUR_FOUR
    )
    assert [c.chord.text for c in harmony.chords] == ["Bbm", "Eb", "F#m7", "Cm", "Db/Ab"]
