# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Shared builders for the album tracklist, concept and cast tests."""

import json
from typing import Any

from engineering_influence.infrastructure.music_profiles.toml_genre_profile_library import (
    TomlGenreProfileLibrary,
)
from engineering_influence.services.genre_profile_parser import GenreProfileParser

GENRES = TomlGenreProfileLibrary(GenreProfileParser())
POP = GENRES.get("pop")

CONCEPT = {
    "title": "Long Drive",
    "arc": "From leaving home to arriving somewhere new.",
    "themes": ["distance", "nerve"],
    "palette": ["acoustic guitar", "wide reverb"],
    "sequencing": "Start quiet, peak in the middle, end settled.",
    "religious": False,
    "political": False,
}


def song(number: int = 1, **changes: Any) -> dict[str, Any]:
    values: dict[str, Any] = {
        "title": f"Song {number}",
        "premise": "A car leaves a town.",
        "form": 0,
        "key": "C major",
        "bpm": POP.tempo_min,
        "meter": POP.meters[0],
        "seconds": 200,
        "arousal": 3,
    }
    return {**values, **changes}


def tracklist(count: int = 3, **changes: Any) -> str:
    return json.dumps({"songs": [song(n, **changes) for n in range(1, count + 1)]})


def concept(**changes: Any) -> str:
    return json.dumps({**CONCEPT, **changes})
