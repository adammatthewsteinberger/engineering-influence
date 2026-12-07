from pathlib import Path

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.music_profiles.toml_genre_profile_library import (
    TomlGenreProfileLibrary,
)
from engineering_influence.services.genre_profile_parser import GenreProfileParser

SHIPPED = [
    "blues",
    "country",
    "electronic_synthpop",
    "gospel",
    "hymn",
    "indie_folk",
    "jazz_standard",
    "pop",
    "rnb_soul",
    "rock",
    "singer_songwriter",
    "worship_ccm",
]


def library(*folders: Path) -> TomlGenreProfileLibrary:
    return TomlGenreProfileLibrary(GenreProfileParser(), folders)


def test_twelve_profiles_ship_in_the_wheel() -> None:
    assert library().names() == tuple(sorted(SHIPPED))


@pytest.mark.parametrize("name", SHIPPED)
def test_every_shipped_profile_loads_and_names_itself(name: str) -> None:
    profile = library().get(name)
    assert profile.name == name
    assert profile.min_seconds < profile.max_seconds


def test_hymns_and_folk_move_by_step_more_than_pop() -> None:
    profiles = library()
    assert profiles.get("hymn").step_inertia > 0.5 > profiles.get("pop").step_inertia


def test_an_unknown_genre_lists_the_known_ones() -> None:
    with pytest.raises(ApplicationError) as caught:
        library().get("polka")
    assert caught.value.code == "GENRE_UNKNOWN"
    assert caught.value.http_status == 404
    assert "blues, country" in caught.value.message


def test_a_folder_adds_a_genre_and_can_replace_a_shipped_one(tmp_path: Path) -> None:
    shipped = library().get("pop")
    text = (
        Path(__file__).parents[3]
        / "src/engineering_influence/infrastructure/music_profiles/genres/pop.toml"
    ).read_text(encoding="utf-8")
    (tmp_path / "mine.toml").write_text(text.replace('name = "pop"', 'name = "polka"'))
    (tmp_path / "pop.toml").write_text(
        text.replace("max_mean_interval = 4.0", "max_mean_interval = 9.0")
    )
    (tmp_path / "notes.txt").write_text("not a profile")
    profiles = library(tmp_path)
    assert "polka" in profiles.names()
    assert profiles.get("pop").max_mean_interval == 9.0
    assert shipped.max_mean_interval == 4.0


def test_a_missing_folder_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ApplicationError) as caught:
        library(tmp_path / "nope").names()
    assert caught.value.code == "GENRE_PROFILE_INVALID"
    assert caught.value.http_status == 400
    assert "is not a folder" in caught.value.message


@pytest.mark.parametrize("text", ["this is = not toml [", 'name = "x"'])
def test_a_bad_file_is_refused_and_named(tmp_path: Path, text: str) -> None:
    (tmp_path / "bad.toml").write_text(text)
    with pytest.raises(ApplicationError) as caught:
        library(tmp_path).names()
    assert caught.value.code == "GENRE_PROFILE_INVALID"
    assert "bad.toml" in caught.value.message


def test_the_profiles_load_once() -> None:
    calls: list[int] = []

    def packaged() -> dict[str, str]:
        calls.append(1)
        return {}

    profiles = TomlGenreProfileLibrary(GenreProfileParser(), (), packaged)
    profiles.names()
    profiles.names()
    assert len(calls) == 1


POP_TEXT = (
    Path(__file__).parents[3]
    / "src/engineering_influence/infrastructure/music_profiles/genres/pop.toml"
).read_text(encoding="utf-8")


def test_a_hidden_copy_left_by_macos_is_skipped(tmp_path: Path) -> None:
    (tmp_path / "._pop.toml").write_bytes(b"\xff\xfe\x00binary")
    assert library(tmp_path).names() == tuple(sorted(SHIPPED))


@pytest.mark.parametrize("kind", ["directory", "dangling_link", "not_utf8"])
def test_an_unreadable_entry_is_refused_and_named(tmp_path: Path, kind: str) -> None:
    entry = tmp_path / "x.toml"
    if kind == "directory":
        entry.mkdir()
    elif kind == "dangling_link":
        entry.symlink_to(tmp_path / "missing")
    else:
        entry.write_bytes(b"\xff\xfe")
    with pytest.raises(ApplicationError) as caught:
        library(tmp_path).names()
    assert caught.value.code == "GENRE_PROFILE_INVALID"
    assert "x.toml" in caught.value.message
    assert "cannot be read" in caught.value.message


def test_a_folder_file_named_like_a_shipped_one_does_not_displace_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "pop.toml").write_text(POP_TEXT.replace('name = "pop"', 'name = "rock"'))
    monkeypatch.chdir(tmp_path)
    profiles = library(Path())
    assert "pop" in profiles.names()
    assert profiles.get("rock").title == "Pop"
