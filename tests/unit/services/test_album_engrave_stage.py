"""The engrave stage: each stored score becomes a lead sheet, a PDF and a preview, and the PDFs are bound into a songbook."""

import asyncio
from collections.abc import Callable, Sequence
from dataclasses import replace

import pytest
from album_fixtures import tracklist

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.engraver_interface import EngraverInterface
from engineering_influence.interfaces.songbook_binder_interface import SongbookBinderInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.sheet_engraving import SheetEngraving
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.services.album_engrave_stage_executor import AlbumEngraveStageExecutor
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.lily_pond_source_interface import (
    LilyPondSourceInterface,
)
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.score_json import ScoreJson
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000


class Source(LilyPondSourceInterface):
    """Writes the score's title as its source, so a test can tell which score became which sheet."""

    def write(self, score: Score) -> str:
        return f"source of {score.title}"


class Engraver(EngraverInterface):
    """Engraves every source as a PDF named for it, unless the source is one it was told to reject."""

    def __init__(self, reject: str | None = None) -> None:
        self.reject = reject
        self.asked: list[str] = []

    def locate(self) -> str:
        return "/usr/bin/lilypond"

    def engrave(self, source: str) -> SheetEngraving:
        self.asked.append(source)
        if self.reject and self.reject in source:
            return SheetEngraving(1, b"", b"", 0, "error: bad lyrics\nin line 7")
        return SheetEngraving(0, f"pdf of {source}".encode(), b"<svg/>", 1, "ok")


class Binder(SongbookBinderInterface):
    def __init__(self) -> None:
        self.bound: list[Sequence[tuple[str, bytes]]] = []

    def bind(self, songs: Sequence[tuple[str, bytes]]) -> bytes:
        self.bound.append(list(songs))
        return b"songbook"


def executor(store: InMemoryArtifactStore, engraver: Engraver, binder: Binder) -> object:
    return AlbumEngraveStageExecutor(
        store, TracklistParser(ModelJson()), ScoreJson(), Source(), engraver, binder
    )


def run_for() -> BookRun:
    return BookRun(
        "run-1",
        BookBrief(BookKind.ALBUM, "a long drive", CAP, album=AlbumSpec("pop", songs=3)),
        AlbumRecipes().plan(),
        Budget(cap=CAP),
        stage="engrave",
    )


def stocked(build_score: Callable[..., Score], songs: int = 3) -> InMemoryArtifactStore:
    store = InMemoryArtifactStore()
    store.put("run-1", "tracklist.md", tracklist(songs).encode())
    for number in range(1, songs + 1):
        score = replace(
            build_score([(64, 0, 480, 0)], (Syllable("la", 1, False, True, True),)),
            title=f"Song {number}",
        )
        store.put("run-1", f"score/song_{number:02d}.json", ScoreJson().dumps(score).encode())
    return store


def go(store: InMemoryArtifactStore, engraver: Engraver, binder: Binder) -> None:
    stage = executor(store, engraver, binder)
    asyncio.run(stage.execute(run_for(), 1))  # type: ignore[attr-defined]


def test_every_song_is_stored_as_source_pdf_and_preview(
    build_score: Callable[..., Score],
) -> None:
    store, engraver = stocked(build_score), Engraver()
    go(store, engraver, Binder())
    assert engraver.asked == ["source of Song 1", "source of Song 2", "source of Song 3"]
    for number in (1, 2, 3):
        name = f"sheets/song_{number:02d}"
        assert store.get("run-1", f"{name}.ly") == f"source of Song {number}".encode()
        assert store.get("run-1", f"{name}.pdf") == f"pdf of source of Song {number}".encode()
        assert store.get("run-1", f"{name}.svg") == b"<svg/>"


def test_the_songbook_binds_the_pdfs_in_tracklist_order_under_the_song_titles(
    build_score: Callable[..., Score],
) -> None:
    store, binder = stocked(build_score), Binder()
    go(store, Engraver(), binder)
    assert binder.bound == [
        [(f"Song {n}", f"pdf of source of Song {n}".encode()) for n in (1, 2, 3)]
    ]
    assert store.get("run-1", "sheets/songbook.pdf") == b"songbook"


def test_a_song_with_a_stored_pdf_is_not_engraved_again_but_is_in_the_songbook(
    build_score: Callable[..., Score],
) -> None:
    store, engraver, binder = stocked(build_score), Engraver(), Binder()
    store.put("run-1", "sheets/song_02.pdf", b"earlier pdf")
    go(store, engraver, binder)
    assert engraver.asked == ["source of Song 1", "source of Song 3"]
    assert store.get("run-1", "sheets/song_02.pdf") == b"earlier pdf"
    assert binder.bound[0][1] == ("Song 2", b"earlier pdf")


def test_a_run_that_stopped_between_the_puts_keeps_what_it_stored(
    build_score: Callable[..., Score],
) -> None:
    store = stocked(build_score, 1)
    store.put("run-1", "sheets/song_01.ly", b"earlier source")
    go(store, Engraver(), Binder())
    assert store.get("run-1", "sheets/song_01.ly") == b"earlier source"
    assert store.get("run-1", "sheets/song_01.pdf") == b"pdf of source of Song 1"


def test_a_stored_songbook_is_kept(build_score: Callable[..., Score]) -> None:
    store, binder = stocked(build_score, 1), Binder()
    store.put("run-1", "sheets/songbook.pdf", b"earlier book")
    go(store, Engraver(), binder)
    assert store.get("run-1", "sheets/songbook.pdf") == b"earlier book"
    assert binder.bound == []


def test_a_song_lilypond_rejects_stops_the_stage_naming_the_song_and_quoting_the_log(
    build_score: Callable[..., Score],
) -> None:
    store = stocked(build_score)
    with pytest.raises(ApplicationError) as stopped:
        go(store, Engraver(reject="Song 2"), Binder())
    assert stopped.value.code == "STAGE_OUTPUT_INVALID" and stopped.value.http_status == 422
    assert "song 2" in stopped.value.message and "in line 7" in stopped.value.message
    names = store.names("run-1")
    assert "sheets/song_01.pdf" in names
    assert not any(n.startswith("sheets/song_02") or n.endswith("songbook.pdf") for n in names)


@pytest.mark.parametrize("missing", ["tracklist.md", "score/song_02.json"])
def test_a_missing_input_stops_the_stage_before_anything_is_engraved(
    missing: str, build_score: Callable[..., Score]
) -> None:
    full = stocked(build_score)
    store = InMemoryArtifactStore()
    for name in (n for n in full.names("run-1") if n != missing):
        store.put("run-1", name, full.get("run-1", name) or b"")
    engraver = Engraver()
    with pytest.raises(ApplicationError) as stopped:
        go(store, engraver, Binder())
    assert stopped.value.code == "STAGE_INPUT_MISSING" and missing in stopped.value.message
    assert engraver.asked == []


def test_a_stage_run_for_a_book_that_is_not_an_album_is_refused(
    build_score: Callable[..., Score],
) -> None:
    stage = executor(stocked(build_score), Engraver(), Binder())
    novel = BookRun(
        "run-1", BookBrief(BookKind.NOVEL, "x", CAP), NovelRecipes().plan(), Budget(cap=CAP)
    )
    with pytest.raises(ApplicationError) as stopped:
        asyncio.run(stage.execute(novel, 1))  # type: ignore[attr-defined]
    assert stopped.value.code == "STAGE_KIND_UNSUPPORTED"
