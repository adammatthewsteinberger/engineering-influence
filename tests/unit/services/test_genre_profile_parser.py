import tomllib
from typing import Any

import pytest

from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.services.genre_profile_parser import GenreProfileParser

TEXT = """
name = "pop"
title = "Pop"
forms = [["verse", "chorus"], ["verse", "chorus", "bridge", "chorus"]]
min_seconds = 150
max_seconds = 210
first_chorus_min = 30
first_chorus_max = 50
tempo_min = 90
tempo_max = 128
meters = ["4/4"]
harmony_style = "functional"
max_borrowed = 2
step_inertia = 0.02
max_mean_interval = 4.0
hook_low = 5
hook_high = 7
swing = 0.0
instrumentation = [0, 25]
drum_groove = "backbeat"
voice_styles = ["clean"]
singalong = false
"""
parser = GenreProfileParser()


def table(**changes: object) -> dict[str, Any]:
    data = tomllib.loads(TEXT)
    data.update(changes)
    return data


def test_a_table_becomes_a_profile() -> None:
    profile = parser.parse(table())
    assert profile.forms[0] == (SectionLabel.VERSE, SectionLabel.CHORUS)
    assert profile.meters == ("4/4",)
    assert profile.instrumentation == (0, 25)


def test_a_missing_key_is_named() -> None:
    data = table()
    del data["swing"]
    del data["title"]
    with pytest.raises(ValueError, match="missing key.*title, swing|missing key.*swing"):
        parser.parse(data)


def test_an_unknown_key_is_named() -> None:
    with pytest.raises(ValueError, match="unknown key.*loudness"):
        parser.parse(table(loudness=1))


@pytest.mark.parametrize("forms", ["verse", ["verse"], [["verse", "solo"]]])
def test_forms_are_lists_of_section_labels(forms: object) -> None:
    with pytest.raises(ValueError, match="forms"):
        parser.parse(table(forms=forms))


def test_a_list_field_must_be_a_list() -> None:
    with pytest.raises(ValueError, match="meters, voice_styles must be a list"):
        parser.parse(table(meters="4/4", voice_styles="clean"))


def test_a_value_the_model_refuses_is_refused() -> None:
    with pytest.raises(ValueError, match="harmony_style"):
        parser.parse(table(harmony_style="jazzy"))
