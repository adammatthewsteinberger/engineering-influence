# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""An album run: the sheet music can be made now, the release stages cannot yet, and the run stops where the options say."""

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
from engineering_influence.services.interfaces.album_preflight_interface import (
    AlbumPreflightInterface,
)
from engineering_influence.services.novel_recipes import NovelRecipes

ALBUM = BookBrief(BookKind.ALBUM, "a long drive", 5_000_000, album=AlbumSpec("pop"))
NOVEL = BookBrief(BookKind.NOVEL, "a heist", 5_000_000)
PLANS = {BookKind.ALBUM: AlbumRecipes().plan()}


class Preflight(AlbumPreflightInterface):
    """Records what it is asked and refuses when told to."""

    def __init__(self, refuse: bool = False) -> None:
        self.refuse = refuse
        self.asked: list[tuple[BookBrief, bool]] = []

    def check(self, brief: BookBrief, release: bool) -> None:
        self.asked.append((brief, release))
        if self.refuse:
            raise ApplicationError(code="GENRE_UNKNOWN", message="no such genre", http_status=422)


def creator(
    runs: InMemoryRunRepository | None = None, preflight: Preflight | None = None
) -> CreateRun:
    """A build whose album plan is injected and whose release stages are taken to exist."""
    return CreateRun(
        runs or InMemoryRunRepository(),
        InMemoryQueue(),
        plans=PLANS,
        artifacts=InMemoryArtifactStore(),
        preflight=preflight,
        album_release=True,
    )


def test_a_build_with_no_album_plan_cannot_start_an_album() -> None:
    runs = InMemoryRunRepository()
    with pytest.raises(ApplicationError) as refused:
        CreateRun(runs, InMemoryQueue(), plans={}).create(ALBUM)
    assert refused.value.code == "RUN_KIND_UNSUPPORTED"
    assert refused.value.message == "this build cannot start an album book"
    assert list(runs.run_ids()) == []


def test_the_default_build_makes_an_album_up_to_the_sheet_music() -> None:
    run = CreateRun(InMemoryRunRepository(), InMemoryQueue()).create(ALBUM, release=False)
    assert run.plan.stages == AlbumRecipes.STAGES[:7] and run.stage == "concept"


def test_the_default_build_refuses_a_release_because_its_tools_are_not_checked() -> None:
    runs = InMemoryRunRepository()
    with pytest.raises(ApplicationError) as refused:
        CreateRun(runs, InMemoryQueue()).create(ALBUM)
    assert refused.value.code == "RUN_KIND_UNSUPPORTED"
    assert "only ``ei book create`` can start an album" in refused.value.message
    assert (
        "any other entry point can start one" not in refused.value.message
    )  # none can: no brief asks for no release
    assert list(runs.run_ids()) == []


def test_the_pre_flight_is_asked_about_the_brief_and_whether_it_is_a_release() -> None:
    preflight = Preflight()
    creator(preflight=preflight).create(ALBUM, release=False)
    creator(preflight=preflight).create(ALBUM)
    assert preflight.asked == [(ALBUM, False), (ALBUM, True)]


def test_a_pre_flight_that_refuses_stops_the_run_before_anything_is_saved() -> None:
    runs = InMemoryRunRepository()
    with pytest.raises(ApplicationError) as refused:
        creator(runs, Preflight(refuse=True)).create(ALBUM)
    assert refused.value.code == "GENRE_UNKNOWN"
    assert list(runs.run_ids()) == []


def test_a_book_that_is_not_an_album_is_not_pre_flighted() -> None:
    preflight = Preflight()
    CreateRun(
        InMemoryRunRepository(),
        InMemoryQueue(),
        plans={BookKind.NOVEL: NovelRecipes().plan()},
        preflight=preflight,
    ).create(NOVEL)
    assert preflight.asked == []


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
