# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""A song plan and a tracklist refuse what cannot be built."""

import pytest

from engineering_influence.models.music.key_signature import KeySignature
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.models.music.tracklist import Tracklist
from engineering_influence.models.music.voice_request import VoiceRequest


def plan(number: int = 1, **changes: object) -> SongPlan:
    values: dict[str, object] = {
        "number": number,
        "title": "Song",
        "premise": "A car leaves.",
        "form": 0,
        "key": KeySignature("C", "major"),
        "bpm": 100,
        "meter": "4/4",
        "seconds": 200,
        "arousal": 3,
        "request": VoiceRequest(),
    }
    return SongPlan(**{**values, **changes})  # type: ignore[arg-type]


def test_a_valid_song_plan_is_built() -> None:
    assert plan().bpm == 100


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("number", True, "whole numbers"),
        ("bpm", 100.5, "whole numbers"),
        ("number", 0, "from 1"),
        ("form", -1, "from 1"),
        ("title", " ", "title and a premise"),
        ("premise", 3, "title and a premise"),
        ("bpm", 29, "30 to 300"),
        ("bpm", 301, "30 to 300"),
        ("meter", "four", "meter"),
        ("meter", 4, "meter"),
        ("seconds", 89, "90 to 360"),
        ("seconds", 361, "90 to 360"),
        ("arousal", 0, "1 to 5"),
        ("arousal", 6, "1 to 5"),
    ],
)
def test_a_song_plan_outside_its_limits_is_refused(field: str, value: object, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        plan(**{field: value})


def test_a_tracklist_numbers_its_songs_in_order() -> None:
    assert len(Tracklist((plan(1), plan(2))).songs) == 2


@pytest.mark.parametrize("songs", [(), [plan(1)], (plan(2),), (plan(1), plan(3))])
def test_a_tracklist_with_no_songs_or_gaps_is_refused(songs: object) -> None:
    with pytest.raises(ValueError, match="tracklist"):
        Tracklist(songs)  # type: ignore[arg-type]


def test_a_song_knows_its_meter_and_tempo_as_music_models() -> None:
    song = plan(1, meter="6/8", bpm=96)
    assert (song.time.numerator, song.time.denominator) == (6, 8)
    assert song.tempo.bpm == 96
