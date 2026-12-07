# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""An album run: refused by default until its stages exist, and with a plan injected it stops where the options say."""

import hashlib

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.infrastructure.in_memory_queue import InMemoryQueue
from engineering_influence.infrastructure.in_memory_run_repository import InMemoryRunRepository
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.source_entry import SourceEntry
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.create_run import CreateRun

ALBUM = BookBrief(BookKind.ALBUM, "a long drive", 5_000_000, album=AlbumSpec("pop"))
NOVEL = BookBrief(BookKind.NOVEL, "a heist", 5_000_000)
PLANS = {BookKind.ALBUM: AlbumRecipes().plan()}


def creator(runs: InMemoryRunRepository | None = None) -> CreateRun:
    return CreateRun(
        runs or InMemoryRunRepository(),
        InMemoryQueue(),
        plans=PLANS,
        artifacts=InMemoryArtifactStore(),
    )


def test_this_build_cannot_start_an_album_yet() -> None:
    runs = InMemoryRunRepository()
    with pytest.raises(ApplicationError) as refused:
        CreateRun(runs, InMemoryQueue()).create(ALBUM)
    assert refused.value.code == "RUN_KIND_UNSUPPORTED"
    assert refused.value.message == "this build cannot start an album book"
    assert list(runs.run_ids()) == []


def test_an_album_run_keeps_the_whole_plan_by_default() -> None:
    run = creator().create(ALBUM)
    assert tuple(run.plan.stages) == AlbumRecipes.STAGES


def test_no_release_ends_the_plan_at_the_sheet_music() -> None:
    run = creator().create(ALBUM, release=False)
    assert tuple(run.plan.stages) == AlbumRecipes.STAGES[:7]
    assert run.plan.stages[-1] == "engrave"


def test_no_release_and_a_stop_stage_take_the_earlier_end() -> None:
    run = creator().create(ALBUM, (), None, "lyrics", release=False)
    assert run.plan.stages[-1] == "lyrics"


def test_a_stop_stage_after_the_sheet_music_is_refused_without_a_release() -> None:
    runs = InMemoryRunRepository()
    with pytest.raises(ApplicationError) as refused:
        creator(runs).create(ALBUM, (), None, "master", release=False)
    assert refused.value.code == "STOP_STAGE_UNKNOWN"
    assert list(runs.run_ids()) == []


def test_no_release_is_for_albums_only() -> None:
    runs = InMemoryRunRepository()
    with pytest.raises(ApplicationError) as refused:
        CreateRun(runs, InMemoryQueue()).create(NOVEL, release=False)
    assert refused.value.code == "RUN_KIND_UNSUPPORTED"
    assert "--no-release" in refused.value.message
    assert list(runs.run_ids()) == []


def test_no_release_is_for_a_book_run_not_an_audiobook_run() -> None:
    with pytest.raises(ApplicationError) as refused:
        CreateRun(InMemoryRunRepository(), InMemoryQueue()).create(
            NOVEL, mode="audiobook", release=False
        )
    assert refused.value.code == "RUN_KIND_UNSUPPORTED"


def test_an_album_takes_no_source_folder() -> None:
    runs = InMemoryRunRepository()
    source = SourceEntry(1, "one", hashlib.sha256(b"one").hexdigest())
    with pytest.raises(ApplicationError) as refused:
        creator(runs).create(ALBUM, (source,))
    assert refused.value.code == "RUN_KIND_UNSUPPORTED"
    assert "no source folder" in refused.value.message
    assert list(runs.run_ids()) == []


def test_an_album_cannot_be_narrated() -> None:
    with pytest.raises(ApplicationError) as refused:
        creator().create(ALBUM, mode="audiobook")
    assert refused.value.code == "RUN_KIND_UNSUPPORTED"


def test_an_unknown_genre_is_refused_before_anything_is_saved() -> None:
    from engineering_influence.infrastructure.music_profiles.toml_genre_profile_library import (
        TomlGenreProfileLibrary,
    )
    from engineering_influence.services.genre_profile_parser import GenreProfileParser

    runs = InMemoryRunRepository()
    polka = BookBrief(BookKind.ALBUM, "a dance", 5_000_000, album=AlbumSpec("polka"))
    guarded = CreateRun(
        runs,
        InMemoryQueue(),
        plans=PLANS,
        genres=TomlGenreProfileLibrary(GenreProfileParser()),
    )
    with pytest.raises(ApplicationError) as refused:
        guarded.create(polka)
    assert refused.value.code == "GENRE_UNKNOWN"
    assert list(runs.run_ids()) == []
    assert guarded.create(ALBUM).stage == "concept"
