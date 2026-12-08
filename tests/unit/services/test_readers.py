import pytest

from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.services.json_object_reader import JsonObjectReader
from engineering_influence.services.section_label_reader import SectionLabelReader


@pytest.mark.parametrize(
    "text, label",
    [
        ("chorus", SectionLabel.CHORUS),
        ("Chorus (x2)", SectionLabel.CHORUS),
        ("Verse 1", SectionLabel.VERSE),
        ("Pre-Chorus", SectionLabel.PRE_CHORUS),
        ("pre chorus", SectionLabel.PRE_CHORUS),
        ("Hook", SectionLabel.CHORUS),
        ("Bridge / Breakdown", SectionLabel.BRIDGE),
    ],
)
def test_a_section_label_is_read(text: str, label: SectionLabel) -> None:
    assert SectionLabelReader().read(text) is label


def test_an_unknown_section_label_is_refused() -> None:
    with pytest.raises(ValueError, match="'Solo' is not a section label"):
        SectionLabelReader().read("Solo")


@pytest.mark.parametrize(
    "text",
    ['{"a": 1}', 'Here you go:\n```json\n{"a": 1}\n```\nEnjoy', 'text {"a": 1} text'],
)
def test_the_json_object_is_found_in_a_reply(text: str) -> None:
    assert JsonObjectReader().read(text) == {"a": 1}


@pytest.mark.parametrize("text", ["no braces", "} backwards {"])
def test_a_reply_with_no_object_is_refused(text: str) -> None:
    with pytest.raises(ValueError, match="no JSON object"):
        JsonObjectReader().read(text)


def test_invalid_json_is_refused() -> None:
    with pytest.raises(ValueError, match="not valid"):
        JsonObjectReader().read("{nope}")


def test_json_nested_too_deeply_is_refused() -> None:
    # Python 3.14 parses very deep JSON without raising, so the interpreter's limit is simulated
    def too_deep(text: str) -> object:
        raise RecursionError

    with pytest.raises(ValueError, match="nested too deeply"):
        JsonObjectReader(too_deep).read('{"a": [[[]]]}')


def test_objects_run_together_in_a_list_are_split_where_a_key_repeats() -> None:
    text = (
        '{"sections": [{"label": "verse", "lines": ["a"], "label": "chorus", "lines": ["b"],'
        ' "label": "verse", "lines": ["c"]}, {"label": "bridge", "lines": ["d"]}]}'
    )
    assert JsonObjectReader().read(text) == {
        "sections": [
            {"label": "verse", "lines": ["a"]},
            {"label": "chorus", "lines": ["b"]},
            {"label": "verse", "lines": ["c"]},
            {"label": "bridge", "lines": ["d"]},
        ]
    }


def test_runs_are_split_at_every_depth_of_lists() -> None:
    text = '{"a": [[{"x": 1, "x": 2}]], "b": {"c": [{"y": 1, "z": 2, "y": 3}]}}'
    assert JsonObjectReader().read(text) == {
        "a": [[{"x": 1}, {"x": 2}]],
        "b": {"c": [{"y": 1, "z": 2}, {"y": 3}]},
    }


def test_a_repeated_key_outside_a_list_keeps_its_last_value_as_json_does() -> None:
    text = '{"title": "a", "title": "b", "inner": {"k": 1, "k": {"m": [{"n": 1, "n": 2}]}}}'
    assert JsonObjectReader().read(text) == {
        "title": "b",
        "inner": {"k": {"m": [{"n": 1}, {"n": 2}]}},
    }


def test_list_objects_left_unclosed_are_closed_where_the_next_one_starts() -> None:
    # Album runs 12 and 14: every section's "}" was missing before the next section's "{".
    text = (
        '{"title": "T", "sections": [{"label": "verse", "lines": ["a", "b"],'
        ' {"label": "chorus", "lines": ["c"]]}'
    )
    assert JsonObjectReader().read(text) == {
        "title": "T",
        "sections": [{"label": "verse", "lines": ["a", "b"]}, {"label": "chorus", "lines": ["c"]}],
    }


def test_a_stray_quote_before_a_list_object_is_dropped() -> None:
    # Album run 18: song 6's first chords, 89 bars and right, wrote '},"{"label"' between every two sections.
    text = (
        '{"sections": [{"label": "intro", "bars": [["Bb"]]},"{"label": "verse", "bars": [["F"]]},'
        ' " {"label": "outro", "bars": [["Bb"]]}]}'
    )
    assert JsonObjectReader().read(text) == {
        "sections": [
            {"label": "intro", "bars": [["Bb"]]},
            {"label": "verse", "bars": [["F"]]},
            {"label": "outro", "bars": [["Bb"]]},
        ]
    }


def test_list_objects_written_as_escaped_strings_are_read() -> None:
    # Album run 19: song 9's first chords wrote every section after the first as '"{\"label\":\"verse\", ...'.
    text = (
        '{"sections":[{"label":"intro","bars":[["D"]]},"{\\"label\\":\\"verse\\",\\"bars\\":[[\\"G\\"]]},'
        '"{\\"label\\":\\"outro\\",\\"bars\\":[[\\"D\\"]]}]}'
    )
    assert JsonObjectReader().read(text) == {
        "sections": [
            {"label": "intro", "bars": [["D"]]},
            {"label": "verse", "bars": [["G"]]},
            {"label": "outro", "bars": [["D"]]},
        ]
    }


def test_a_list_closed_twice_at_the_end_of_an_object_is_closed_once() -> None:
    # Album run 19: song 9's second and third chords ended '["D"]]]}]}', one "]" too many.
    text = '{"sections":[{"label":"intro","bars":[["D"]]},{"label":"outro","bars":[["A"],["D"]]]}]}'
    assert JsonObjectReader().read(text) == {
        "sections": [
            {"label": "intro", "bars": [["D"]]},
            {"label": "outro", "bars": [["A"], ["D"]]},
        ]
    }


def test_a_quote_escaped_inside_a_line_survives_a_repair() -> None:
    # The repairs are tried smallest first, so an unclosed object is closed without un-escaping a quoted word.
    text = '{"sections": [{"label": "verse", "lines": ["he said \\"go\\""], {"label": "chorus", "lines": ["c"]]}'
    assert JsonObjectReader().read(text)["sections"][0]["lines"] == ['he said "go"']


def test_json_the_closing_repair_cannot_mend_is_still_refused() -> None:
    with pytest.raises(ValueError, match="not valid"):
        JsonObjectReader().read('{"sections": [{"label": "verse", "lines": ["a"], {"oops"]]}')
