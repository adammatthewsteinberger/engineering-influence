from dataclasses import replace

import pytest

from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.section_label import SectionLabel

POP = GenreProfile(
    name="pop",
    title="Pop",
    forms=((SectionLabel.VERSE, SectionLabel.CHORUS),),
    min_seconds=150,
    max_seconds=210,
    first_chorus_min=30,
    first_chorus_max=50,
    tempo_min=90,
    tempo_max=128,
    meters=("4/4",),
    harmony_style="functional",
    max_borrowed=2,
    step_inertia=0.02,
    max_mean_interval=4.0,
    hook_low=5,
    hook_high=7,
    swing=0.0,
    instrumentation=(0, 25),
    drum_groove="backbeat",
    voice_styles=("clean",),
    singalong=False,
)


def test_a_valid_profile_is_built() -> None:
    assert POP.name == "pop"


@pytest.mark.parametrize(
    "change, message",
    [
        ({"name": "Pop"}, "name is lower case"),
        ({"name": ""}, "name is lower case"),
        ({"title": " "}, "name is lower case"),
        ({"drum_groove": 3}, "name is lower case"),
        ({"forms": ()}, "forms is"),
        ({"forms": ((),)}, "forms is"),
        ({"forms": (("verse",),)}, "forms is"),
        ({"min_seconds": True}, "whole numbers"),
        ({"tempo_min": 90.5}, "whole numbers"),
        ({"instrumentation": (1.5,)}, "whole numbers"),
        ({"min_seconds": 0}, "min_seconds"),
        ({"min_seconds": 60}, "min_seconds"),
        ({"max_seconds": 400}, "min_seconds"),
        ({"first_chorus_min": 400, "first_chorus_max": 500}, "first_chorus_min"),
        ({"hook_high": 25}, "hook band"),
        ({"max_borrowed": 13}, "hook band"),
        ({"meters": ("4/4", "4/4")}, "different meters"),
        ({"meters": ("04/4",)}, "meters is"),
        ({"meters": ("1000/4",)}, "meters is"),
        ({"voice_styles": ("clean", "clean")}, "different text"),
        ({"max_mean_interval": float("nan")}, "finite"),
        ({"max_mean_interval": float("inf")}, "finite"),
        ({"max_mean_interval": True}, "finite"),
        ({"min_seconds": 300}, "min_seconds"),
        ({"first_chorus_min": 60}, "first_chorus_min"),
        ({"first_chorus_min": -1}, "first_chorus_min"),
        ({"tempo_min": 20}, "tempo runs"),
        ({"tempo_max": 301}, "tempo runs"),
        ({"tempo_min": 130}, "tempo runs"),
        ({"hook_low": 0}, "hook band"),
        ({"hook_low": 9}, "hook band"),
        ({"max_borrowed": -1}, "hook band"),
        ({"meters": ()}, "meters is"),
        ({"meters": ("four",)}, "meters is"),
        ({"meters": (4,)}, "meters is"),
        ({"meters": ("4/3",)}, "meters is"),
        ({"harmony_style": "jazzy"}, "harmony_style"),
        ({"instrumentation": ()}, "instrumentation"),
        ({"instrumentation": (128,)}, "instrumentation"),
        ({"voice_styles": ()}, "voice_styles"),
        ({"voice_styles": (" ",)}, "voice_styles"),
        ({"step_inertia": 1.5}, "from 0 to 1"),
        ({"swing": -0.1}, "from 0 to 1"),
        ({"swing": True}, "from 0 to 1"),
        ({"swing": "0"}, "from 0 to 1"),
        ({"max_mean_interval": 0}, "max_mean_interval"),
        ({"max_mean_interval": "4"}, "max_mean_interval"),
        ({"singalong": 1}, "singalong"),
    ],
)
def test_an_unusable_profile_is_refused(change: dict[str, object], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        replace(POP, **change)  # type: ignore[arg-type]


def test_the_refusal_names_the_profile() -> None:
    with pytest.raises(ValueError, match="genre profile 'pop'"):
        replace(POP, swing=2)


def test_a_profile_summarises_its_forms_tempo_meters_and_length_for_a_prompt() -> None:
    from engineering_influence.infrastructure.music_profiles.toml_genre_profile_library import (
        TomlGenreProfileLibrary,
    )
    from engineering_influence.services.genre_profile_parser import GenreProfileParser

    pop = TomlGenreProfileLibrary(GenreProfileParser()).get("pop")
    text = pop.summary()
    assert text.splitlines()[0].startswith("form 0: ")
    assert f"tempo: {pop.tempo_min} to {pop.tempo_max} bpm" in text
    assert f"song length: {pop.min_seconds} to {pop.max_seconds} seconds" in text


def test_every_groove_a_profile_may_name_is_known() -> None:
    assert "backbeat" in GenreProfile.GROOVES and "none" in GenreProfile.GROOVES
    for groove in GenreProfile.GROOVES:
        assert replace(POP, drum_groove=groove).drum_groove == groove


def test_a_groove_nobody_wrote_is_refused() -> None:
    with pytest.raises(ValueError, match="drum_groove is one of"):
        replace(POP, drum_groove="polka")


def test_a_band_of_more_than_fifteen_instruments_is_refused() -> None:
    with pytest.raises(ValueError, match="at most 15"):
        replace(POP, instrumentation=(0,) * 16)
