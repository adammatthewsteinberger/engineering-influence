"""The render_band stage: each stored part of the band becomes a WAV stem."""

import asyncio

import pytest
from album_fixtures import tracklist

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.accompaniment_renderer_interface import (
    AccompanimentRendererInterface,
)
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.rendered_audio import RenderedAudio
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.album_render_band_stage_executor import (
    AlbumRenderBandStageExecutor,
)
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000


class Renderer(AccompanimentRendererInterface):
    """Renders every MIDI file as a WAV named for it, unless the file is one it was told to reject."""

    def __init__(self, reject: bytes | None = None) -> None:
        self.reject = reject
        self.asked: list[bytes] = []

    def locate(self) -> str:
        return "/usr/bin/fluidsynth"

    def render(self, midi: bytes) -> RenderedAudio:
        self.asked.append(midi)
        if midi == self.reject:
            return RenderedAudio(1, b"", 0.0, "fluidsynth: error\nin the file")
        return RenderedAudio(0, b"wav of " + midi, 2.0, "")


def run_for() -> BookRun:
    return BookRun(
        "run-1",
        BookBrief(BookKind.ALBUM, "a long drive", CAP, album=AlbumSpec("pop", songs=2)),
        AlbumRecipes().plan(),
        Budget(cap=CAP),
        stage="render_band",
    )


def stocked(songs: int = 2) -> InMemoryArtifactStore:
    store = InMemoryArtifactStore()
    store.put("run-1", "tracklist.md", tracklist(songs).encode())
    for n in range(1, songs + 1):
        base = f"midi/song_{n:02d}"
        store.put("run-1", f"{base}_vocal.mid", f"vocal {n}".encode())
        for part in ("piano", "drums"):
            store.put("run-1", f"{base}_band_{part}.mid", f"{part} {n}".encode())
        store.put("run-1", f"{base}_band.mid", f"band {n}".encode())
    return store


def stage(store: InMemoryArtifactStore, renderer: Renderer) -> AlbumRenderBandStageExecutor:
    return AlbumRenderBandStageExecutor(store, TracklistParser(ModelJson()), renderer)


def go(store: InMemoryArtifactStore, renderer: Renderer) -> None:
    asyncio.run(stage(store, renderer).execute(run_for(), 1))


def test_every_stored_part_becomes_a_stem_in_song_then_part_order() -> None:
    store, renderer = stocked(), Renderer()
    go(store, renderer)
    assert renderer.asked == [b"drums 1", b"piano 1", b"drums 2", b"piano 2"]
    for n in (1, 2):
        for part in ("piano", "drums"):
            assert (
                store.get("run-1", f"stems/song_{n:02d}/{part}.wav")
                == f"wav of {part} {n}".encode()
            )


def test_the_vocal_guide_and_the_whole_band_file_are_not_rendered() -> None:
    renderer = Renderer()
    go(stocked(1), renderer)
    assert b"vocal 1" not in renderer.asked and b"band 1" not in renderer.asked


def test_a_stem_that_is_stored_is_not_rendered_again() -> None:
    store, renderer = stocked(1), Renderer()
    store.put("run-1", "stems/song_01/piano.wav", b"earlier piano")
    go(store, renderer)
    assert renderer.asked == [b"drums 1"]
    assert store.get("run-1", "stems/song_01/piano.wav") == b"earlier piano"


def test_a_part_fluidsynth_rejects_stops_the_stage_naming_the_song_and_part_and_quoting_the_log() -> (
    None
):
    store = stocked()
    with pytest.raises(ApplicationError) as stopped:
        go(store, Renderer(reject=b"piano 1"))
    assert stopped.value.code == "STAGE_OUTPUT_INVALID" and stopped.value.http_status == 422
    assert "song 1" in stopped.value.message and "piano" in stopped.value.message
    assert "in the file" in stopped.value.message
    assert (
        store.get("run-1", "stems/song_01/drums.wav") == b"wav of drums 1"
    )  # rendered first, kept
    assert store.get("run-1", "stems/song_01/piano.wav") is None
    assert store.get("run-1", "stems/song_02/drums.wav") is None


def test_a_song_not_arranged_yet_stops_the_stage_before_anything_is_rendered() -> None:
    store = stocked()
    renderer = Renderer()
    broken = InMemoryArtifactStore()
    for name in (n for n in store.names("run-1") if n != "midi/song_02_band.mid"):
        broken.put("run-1", name, store.get("run-1", name) or b"")
    with pytest.raises(ApplicationError) as stopped:
        go(broken, renderer)
    assert (
        stopped.value.code == "STAGE_INPUT_MISSING"
        and "midi/song_02_band.mid" in stopped.value.message
    )
    assert renderer.asked == []


def test_a_missing_tracklist_stops_the_stage() -> None:
    with pytest.raises(ApplicationError) as stopped:
        go(InMemoryArtifactStore(), Renderer())
    assert stopped.value.code == "STAGE_INPUT_MISSING" and "tracklist.md" in stopped.value.message


def test_a_stage_run_for_a_book_that_is_not_an_album_is_refused() -> None:
    novel = BookRun(
        "run-1", BookBrief(BookKind.NOVEL, "x", CAP), NovelRecipes().plan(), Budget(cap=CAP)
    )
    with pytest.raises(ApplicationError) as stopped:
        asyncio.run(stage(stocked(), Renderer()).execute(novel, 1))
    assert stopped.value.code == "STAGE_KIND_UNSUPPORTED"
