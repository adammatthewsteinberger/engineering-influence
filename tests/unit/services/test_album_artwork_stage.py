"""The artwork stage: the cover is painted from the concept's title, once."""

import asyncio
import json

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.album_cover_interface import AlbumCoverInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.services.album_artwork_stage_executor import AlbumArtworkStageExecutor
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.novel_recipes import NovelRecipes

CAP = 5_000_000


class Cover(AlbumCoverInterface):
    def __init__(self) -> None:
        self.asked: list[tuple[str, tuple[str, ...], str]] = []

    def paint(self, title: str, palette: tuple[str, ...], seed: str) -> bytes:
        self.asked.append((title, palette, seed))
        return b"JPEG " + title.encode()


def run_for() -> BookRun:
    return BookRun(
        "run-1",
        BookBrief(BookKind.ALBUM, "a long drive", CAP, album=AlbumSpec("pop", songs=2)),
        AlbumRecipes().plan(),
        Budget(cap=CAP),
        stage="artwork",
    )


def concept(**fields: object) -> bytes:
    return (
        "```json\n"
        + json.dumps({"title": "Long Drive", "palette": ["dusk", "asphalt"], **fields})
        + "\n```"
    ).encode()


def go(store: InMemoryArtifactStore, cover: Cover, run: BookRun | None = None) -> None:
    asyncio.run(AlbumArtworkStageExecutor(store, ModelJson(), cover).execute(run or run_for(), 1))


def test_the_cover_is_painted_from_the_concepts_title_and_palette_with_the_run_as_seed() -> None:
    store, cover = InMemoryArtifactStore(), Cover()
    store.put("run-1", "concept.md", concept())
    go(store, cover)
    assert cover.asked == [("Long Drive", ("dusk", "asphalt"), "run-1")]
    assert store.get("run-1", "release/cover.jpg") == b"JPEG Long Drive"


def test_a_concept_with_no_palette_is_painted_with_none() -> None:
    store, cover = InMemoryArtifactStore(), Cover()
    store.put("run-1", "concept.md", (b'{"title": "Plain"}'))
    go(store, cover)
    assert cover.asked[0][1] == ()


def test_a_cover_that_is_stored_is_not_painted_again() -> None:
    store, cover = InMemoryArtifactStore(), Cover()
    store.put("run-1", "release/cover.jpg", b"kept")
    go(store, cover)
    assert cover.asked == [] and store.get("run-1", "release/cover.jpg") == b"kept"


def test_a_missing_concept_stops_the_stage() -> None:
    with pytest.raises(ApplicationError) as error:
        go(InMemoryArtifactStore(), Cover())
    assert error.value.code == "STAGE_INPUT_MISSING" and "concept.md" in error.value.message


def test_a_run_that_is_not_an_album_is_refused() -> None:
    novel = BookRun(
        "run-1", BookBrief(BookKind.NOVEL, "a heist", CAP), NovelRecipes().plan(), Budget(cap=CAP)
    )
    with pytest.raises(ApplicationError) as error:
        go(InMemoryArtifactStore(), Cover(), novel)
    assert error.value.code == "STAGE_KIND_UNSUPPORTED"
