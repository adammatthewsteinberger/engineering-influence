# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Version 1 of the brief gained an optional ``album``; a brief without one reads exactly as it did."""

from typing import Any

import pytest
from pydantic import ValidationError

from engineering_influence.contracts.book_config.v1.book_config_v1 import BookConfigV1
from engineering_influence.contracts.brief.v1.album_brief_v1 import AlbumBriefV1
from engineering_influence.contracts.brief.v1.book_brief_v1 import BookBriefV1
from engineering_influence.models.music.album_spec import AlbumSpec


def brief(**changes: Any) -> dict[str, Any]:
    return {"kind": "album", "idea": "a long drive", "budget_micro_usd": 5_000_000, **changes}


def test_an_album_brief_reads_into_the_model() -> None:
    value = BookBriefV1.model_validate(brief(album={"genre": "folk", "songs": 8, "explicit": True}))
    assert value.schema_version == 1
    assert value.to_model().album == AlbumSpec("folk", songs=8, explicit=True)


def test_the_album_defaults_to_ten_songs() -> None:
    assert AlbumBriefV1.model_validate({"genre": "pop"}).to_model() == AlbumSpec("pop")


def test_a_brief_without_an_album_is_unchanged() -> None:
    value = BookBriefV1.model_validate(brief(kind="novel"))
    assert value.album is None and value.to_model().album is None


def test_an_album_brief_with_no_album_is_refused() -> None:
    with pytest.raises(ValidationError, match="at least a genre"):
        BookBriefV1.model_validate(brief())


def test_album_settings_on_a_novel_are_refused() -> None:
    with pytest.raises(ValidationError, match="apply to an album"):
        BookBriefV1.model_validate(brief(kind="novel", album={"genre": "pop"}))


@pytest.mark.parametrize(
    "album",
    [
        {"genre": "pop", "songs": 0},
        {"genre": "pop", "songs": 21},
        {"genre": "pop", "minutes": 0},
        {"genre": "pop", "stray": 1},
        {"genre": " "},
    ],
)
def test_album_settings_outside_the_limits_are_refused(album: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        AlbumBriefV1.model_validate(album)


def test_settings_the_model_refuses_are_a_validation_error_not_a_crash() -> None:
    with pytest.raises(ValidationError, match="1:30 to 6:00"):
        AlbumBriefV1.model_validate({"genre": "pop", "songs": 10, "minutes": 5})


def test_a_book_config_is_never_an_album() -> None:
    with pytest.raises(ValidationError):
        BookConfigV1.model_validate({"kind": "album"})


@pytest.mark.parametrize(
    "album",
    [
        {"genre": "pop", "songs": True},
        {"genre": "pop", "songs": "3"},
        {"genre": "pop", "explicit": "yes"},
        {"genre": "pop", "minutes": 30.0},
    ],
)
def test_album_settings_are_not_coerced_into_shape(album: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        AlbumBriefV1.model_validate(album)
