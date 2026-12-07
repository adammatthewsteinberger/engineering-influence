# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Reads one genre profile out of a TOML table."""

from collections.abc import Mapping
from typing import Any, ClassVar

from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.services.interfaces.genre_profile_parser_interface import (
    GenreProfileParserInterface,
)


class GenreProfileParser(GenreProfileParserInterface):
    """Every field of ``GenreProfile`` is a key of the table, and ``forms`` is a list of lists of section labels
    such as ``["intro", "verse", "chorus"]``."""

    KEYS: ClassVar[tuple[str, ...]] = (
        "name", "title", "forms", "min_seconds", "max_seconds", "first_chorus_min",
        "first_chorus_max", "tempo_min", "tempo_max", "meters", "harmony_style", "max_borrowed",
        "step_inertia", "max_mean_interval", "hook_low", "hook_high", "swing", "instrumentation",
        "drum_groove", "voice_styles", "singalong",
    )  # fmt: skip

    def parse(self, data: Mapping[str, Any]) -> GenreProfile:
        """The profile in the table. Raise ValueError when a key is missing or a value is not usable."""
        missing = [key for key in self.KEYS if key not in data]
        if missing:
            raise ValueError(f"missing key(s): {', '.join(missing)}")
        unknown = sorted(set(data) - set(self.KEYS))
        if unknown:
            raise ValueError(f"unknown key(s): {', '.join(unknown)}")
        values = dict(data)
        forms = values["forms"]
        if not isinstance(forms, list) or any(not isinstance(form, list) for form in forms):
            raise ValueError("forms is a list of lists of section labels")
        try:
            values["forms"] = tuple(tuple(SectionLabel(label) for label in form) for form in forms)
        except ValueError as error:
            raise ValueError(f"forms: {error}") from error
        lists = ("meters", "instrumentation", "voice_styles")
        bad = [key for key in lists if not isinstance(values[key], list)]
        if bad:
            raise ValueError(f"{', '.join(bad)} must be a list")
        values.update({key: tuple(values[key]) for key in lists})
        return GenreProfile(**values)
