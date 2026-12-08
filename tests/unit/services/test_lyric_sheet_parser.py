import json

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.services.json_object_reader import JsonObjectReader
from engineering_influence.services.lyric_sheet_parser import LyricSheetParser
from engineering_influence.services.section_label_reader import SectionLabelReader

parser = LyricSheetParser(JsonObjectReader(), SectionLabelReader())


def sheet(**overrides: object) -> str:
    data: dict[str, object] = {
        "title": "Water Runs",
        "sections": [
            {"label": "verse", "lines": ["wa-ter runs down, down", "to the sea"]},
            {"label": "Pre-Chorus", "lines": ["hold on"]},
        ],
    }
    data.update(overrides)
    return json.dumps(data)


def test_a_sheet_is_read_into_sections_lines_and_syllabled_words() -> None:
    result = parser.parse(sheet())
    assert result.title == "Water Runs"
    assert [s.label for s in result.sections] == [SectionLabel.VERSE, SectionLabel.PRE_CHORUS]
    first = result.sections[0].lines[0]
    assert [w.parts for w in first.words] == [("wa", "ter"), ("runs",), ("down",), ("down",)]
    assert first.text == "water runs down down"


def test_json_inside_a_code_fence_or_prose_is_found() -> None:
    assert parser.parse(f"Here you go:\n```json\n{sheet()}\n```\nEnjoy").title == "Water Runs"
    assert parser.parse(f"sure {sheet()} done").title == "Water Runs"


def test_punctuation_is_stripped_and_tokens_without_letters_are_dropped() -> None:
    result = parser.parse(
        sheet(sections=[{"label": "verse", "lines": ["“Run,” she said — don’t stop!"]}])
    )
    assert [w.text for w in result.sections[0].lines[0].words] == [
        "Run",
        "she",
        "said",
        "don't",
        "stop",
    ]


@pytest.mark.parametrize(
    "text",
    [
        "",
        "no json here",
        "{not json}",
        "[]",
        json.dumps({"sections": []}),
        json.dumps({"title": "T", "sections": []}),
        json.dumps({"title": "T", "sections": "x"}),
        json.dumps({"title": "T", "sections": ["x"]}),
        json.dumps({"title": "T", "sections": [{"label": "interlude", "lines": ["a"]}]}),
        json.dumps({"title": "T", "sections": [{"label": "verse", "lines": []}]}),
        json.dumps({"title": "T", "sections": [{"label": "verse", "lines": "a"}]}),
        json.dumps({"title": "T", "sections": [{"label": "verse", "lines": [3]}]}),
        json.dumps({"title": "T", "sections": [{"label": "verse", "lines": ["— —"]}]}),
        json.dumps({"title": "T", "sections": [{"label": "verse", "lines": ["in 1999"]}]}),
        json.dumps({"title": "T", "sections": [{"label": 3, "lines": ["a"]}]}),
        json.dumps({"title": 3, "sections": [{"label": "verse", "lines": ["a"]}]}),
    ],
)
def test_text_that_is_not_a_lyric_sheet_is_refused(text: str) -> None:
    with pytest.raises(ApplicationError) as caught:
        parser.parse(text)
    assert caught.value.code == "LYRICS_UNPARSEABLE"
    assert caught.value.http_status == 422


def words(line: str) -> list[str]:
    result = parser.parse(sheet(sections=[{"label": "verse", "lines": [line]}]))
    return [w.text for w in result.sections[0].lines[0].words]


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("I ran\u2014you stayed", ["I", "ran", "you", "stayed"]),
        ("down...and out", ["down", "and", "out"]),
        ("down\u2026and out", ["down", "and", "out"]),
        ("the wa-ter\u2014gone", ["the", "water", "gone"]),
        ("You said, \u2018stay,\u2019 once", ["You", "said", "stay", "once"]),
        ("_love_ me", ["love", "me"]),
        ("'cause I can", ["'cause", "I", "can"]),
    ],
)
def test_dashes_ellipses_quotes_and_emphasis_do_not_glue_words_together(
    line: str, expected: list[str]
) -> None:
    assert words(line) == expected


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("Verse 1", SectionLabel.VERSE),
        ("Chorus (x2)", SectionLabel.CHORUS),
        ("Outro/Fade", SectionLabel.OUTRO),
        ("Hook", SectionLabel.CHORUS),
        ("PRE_CHORUS", SectionLabel.PRE_CHORUS),
    ],
)
def test_common_label_habits_are_read(label: str, expected: SectionLabel) -> None:
    result = parser.parse(sheet(sections=[{"label": label, "lines": ["a"]}]))
    assert result.sections[0].label is expected


def test_a_blank_line_is_a_stanza_break_and_is_skipped() -> None:
    result = parser.parse(sheet(sections=[{"label": "verse", "lines": ["one", "", "  ", "two"]}]))
    assert [line.text for line in result.sections[0].lines] == ["one", "two"]


def test_a_section_of_only_blank_lines_is_refused() -> None:
    with pytest.raises(ApplicationError):
        parser.parse(sheet(sections=[{"label": "verse", "lines": ["", " "]}]))


@pytest.mark.parametrize("line", ["run & hide", "run - hide", "run ' hide"])
def test_a_token_that_is_only_punctuation_is_dropped(line: str) -> None:
    assert words(line) == ["run", "hide"]


@pytest.mark.parametrize("hyphen", ["‐", "‑"])
def test_a_typographic_hyphen_marks_a_syllable_break_as_a_plain_one_does(hyphen: str) -> None:
    result = parser.parse(
        sheet(sections=[{"label": "verse", "lines": [f"night{hyphen}fall wa{hyphen}ter"]}])
    )
    assert [w.parts for w in result.sections[0].lines[0].words] == [
        ("night", "fall"),
        ("wa", "ter"),
    ]


def test_a_soft_hyphen_is_dropped_because_it_is_not_seen_or_sung() -> None:
    result = parser.parse(
        sheet(sections=[{"label": "verse", "lines": ["Si\u00adx-six wa\u00adter"]}])
    )
    assert [w.parts for w in result.sections[0].lines[0].words] == [("Six", "six"), ("water",)]


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("Tray 4 holds", ["Tray", "four", "holds"]),
        ("0 and 13", ["zero", "and", "thirteen"]),
        ("70 below", ["seventy", "below"]),
        ("115 days, 600 sols", ["one", "hundred", "fifteen", "days", "six", "hundred", "sols"]),
        ("all 999", ["all", "nine", "hundred", "ninety", "nine"]),
    ],
)
def test_a_whole_number_below_a_thousand_is_written_out_as_it_is_said(
    line: str, expected: list[str]
) -> None:
    # Album run 14: the brief's "Tray 4" came back as a numeral and cost the song two drafts.
    assert words(line) == expected


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("we count le- ger stays", [("we",), ("count",), ("le", "ger"), ("stays",)]),
        ("we breathe to -gether", [("we",), ("breathe",), ("to", "gether")]),
        ("rain - falls", [("rain",), ("falls",)]),
    ],
)
def test_a_hyphen_left_at_the_edge_of_a_syllable_joins_it_to_the_next(
    line: str, expected: list[tuple[str, ...]]
) -> None:
    # Album run 14: told to keep words apart with spaces, the model wrote "le- ger" and "to- gether".
    result = parser.parse(sheet(sections=[{"label": "verse", "lines": [line]}]))
    assert [w.parts for w in result.sections[0].lines[0].words] == expected


def test_sections_written_as_one_object_with_repeated_keys_are_read_in_order() -> None:
    text = (
        '{"title": "T", "sections": [{"label": "verse", "lines": ["one"],'
        ' "label": "chorus", "lines": ["two"], "label": "verse", "lines": ["three"]}]}'
    )
    result = parser.parse(text)
    assert [(s.label, s.lines[0].words[0].text) for s in result.sections] == [
        (SectionLabel.VERSE, "one"),
        (SectionLabel.CHORUS, "two"),
        (SectionLabel.VERSE, "three"),
    ]


@pytest.mark.parametrize("label", ["intro", "Outro"])
def test_an_empty_intro_or_outro_marks_a_played_part_and_is_dropped(label: str) -> None:
    result = parser.parse(
        sheet(
            sections=[
                {"label": label, "lines": []},
                {"label": "verse", "lines": ["one"]},
                {"label": label, "lines": ["", " "]},
            ]
        )
    )
    assert [section.label for section in result.sections] == [SectionLabel.VERSE]


def test_a_sheet_of_nothing_but_empty_played_parts_is_refused() -> None:
    with pytest.raises(ApplicationError, match="the sheet has no sections"):
        parser.parse(sheet(sections=[{"label": "intro", "lines": []}]))
