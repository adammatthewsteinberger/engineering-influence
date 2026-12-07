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


def test_json_nested_too_deeply_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    # Python 3.14 parses very deep JSON without raising, so the interpreter's limit is simulated
    def too_deep(text: str) -> object:
        raise RecursionError

    monkeypatch.setattr("engineering_influence.services.json_object_reader.json.loads", too_deep)
    with pytest.raises(ValueError, match="nested too deeply"):
        JsonObjectReader().read('{"a": [[[]]]}')
