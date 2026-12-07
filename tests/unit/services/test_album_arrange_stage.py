"""The arrange stage: each stored score becomes a vocal guide and the band's parts, seeded by the run and the song."""

import asyncio
from collections.abc import Callable, Sequence
from dataclasses import replace
from hashlib import sha256

import pytest
from album_fixtures import POP, tracklist

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.genre_profile_library_interface import (
    GenreProfileLibraryInterface,
)
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.arrangement import Arrangement
from engineering_influence.models.music.band_note import BandNote
from engineering_influence.models.music.band_track import BandTrack
from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.services.album_arrange_stage_executor import AlbumArrangeStageExecutor
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.arranger_interface import ArrangerInterface
from engineering_influence.services.interfaces.midi_writer_interface import MidiWriterInterface
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.score_json import ScoreJson
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000


class Genres(GenreProfileLibraryInterface):
    def __init__(self) -> None:
        self.asked: list[str] = []

    def names(self) -> tuple[str, ...]:
        return ("pop",)

    def get(self, name: str) -> GenreProfile:
        self.asked.append(name)
        return POP


class Arranger(ArrangerInterface):
    """A two-part band that records which scores and seeds it was given."""

    def __init__(self) -> None:
        self.asked: list[tuple[str, int]] = []

    def arrange(self, score: Score, profile: GenreProfile, seed: int) -> Arrangement:
        assert profile is POP
        self.asked.append((score.title, seed))
        note = (BandNote(0, 10, 60, 80),)
        return Arrangement(seed, (BandTrack("piano", 0, 0, note), BandTrack("drums", 9, 0, note)))


class Writer(MidiWriterInterface):
    """Writes the title (and the parts asked for) as the file, so a test can tell which file is which."""

    def write(self, score: Score) -> bytes:
        return f"vocal of {score.title}".encode()

    def write_band(
        self, score: Score, arrangement: Arrangement, parts: Sequence[str] | None = None
    ) -> bytes:
        return f"band of {score.title}: {', '.join(parts or arrangement.parts)}".encode()


def run_for() -> BookRun:
    return BookRun(
        "run-1",
        BookBrief(BookKind.ALBUM, "a long drive", CAP, album=AlbumSpec("pop", songs=3)),
        AlbumRecipes().plan(),
        Budget(cap=CAP),
        stage="arrange",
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


def stage(
    store: InMemoryArtifactStore, arranger: Arranger, genres: Genres
) -> AlbumArrangeStageExecutor:
    return AlbumArrangeStageExecutor(
        store, TracklistParser(ModelJson()), ScoreJson(), genres, arranger, Writer()
    )


def go(
    store: InMemoryArtifactStore, arranger: Arranger | None = None, genres: Genres | None = None
) -> None:
    asyncio.run(stage(store, arranger or Arranger(), genres or Genres()).execute(run_for(), 1))


def seed(number: int) -> int:
    return int.from_bytes(sha256(f"run-1:{number}".encode()).digest()[:8], "big")


def test_every_song_stores_the_vocal_guide_each_part_and_the_whole_band(
    build_score: Callable[..., Score],
) -> None:
    store = stocked(build_score, 2)
    go(store)
    for number in (1, 2):
        name = f"midi/song_{number:02d}"
        assert store.get("run-1", f"{name}_vocal.mid") == f"vocal of Song {number}".encode()
        assert (
            store.get("run-1", f"{name}_band_piano.mid") == f"band of Song {number}: piano".encode()
        )
        assert (
            store.get("run-1", f"{name}_band_drums.mid") == f"band of Song {number}: drums".encode()
        )
        assert (
            store.get("run-1", f"{name}_band.mid")
            == f"band of Song {number}: piano, drums".encode()
        )


def test_each_song_is_seeded_from_the_run_and_its_number(build_score: Callable[..., Score]) -> None:
    arranger = Arranger()
    go(stocked(build_score), arranger)
    assert arranger.asked == [("Song 1", seed(1)), ("Song 2", seed(2)), ("Song 3", seed(3))]
    assert len({s for _, s in arranger.asked}) == 3


def test_the_genre_comes_from_the_brief_and_is_read_once(build_score: Callable[..., Score]) -> None:
    genres = Genres()
    go(stocked(build_score), genres=genres)
    assert genres.asked == ["pop"]


def test_a_song_with_a_stored_band_is_not_arranged_again(build_score: Callable[..., Score]) -> None:
    store, arranger = stocked(build_score), Arranger()
    store.put("run-1", "midi/song_02_band.mid", b"earlier band")
    go(store, arranger)
    assert [title for title, _ in arranger.asked] == ["Song 1", "Song 3"]
    assert store.get("run-1", "midi/song_02_band.mid") == b"earlier band"
    assert store.get("run-1", "midi/song_02_vocal.mid") is None


def test_a_run_that_stopped_before_the_band_file_keeps_what_it_stored(
    build_score: Callable[..., Score],
) -> None:
    store = stocked(build_score, 1)
    store.put("run-1", "midi/song_01_vocal.mid", b"earlier vocal")
    store.put("run-1", "midi/song_01_band_piano.mid", b"earlier piano")
    go(store)
    assert store.get("run-1", "midi/song_01_vocal.mid") == b"earlier vocal"
    assert store.get("run-1", "midi/song_01_band_piano.mid") == b"earlier piano"
    assert store.get("run-1", "midi/song_01_band_drums.mid") == b"band of Song 1: drums"
    assert store.get("run-1", "midi/song_01_band.mid") == b"band of Song 1: piano, drums"


def test_when_every_band_is_stored_nothing_is_read_or_arranged(
    build_score: Callable[..., Score],
) -> None:
    store, arranger, genres = stocked(build_score, 1), Arranger(), Genres()
    store.put("run-1", "midi/song_01_band.mid", b"band")
    go(store, arranger, genres)
    assert arranger.asked == [] and genres.asked == []


@pytest.mark.parametrize("missing", ["tracklist.md", "score/song_02.json"])
def test_a_missing_input_stops_the_stage_before_anything_is_arranged(
    missing: str, build_score: Callable[..., Score]
) -> None:
    full = stocked(build_score)
    store = InMemoryArtifactStore()
    for name in (n for n in full.names("run-1") if n != missing):
        store.put("run-1", name, full.get("run-1", name) or b"")
    arranger = Arranger()
    with pytest.raises(ApplicationError) as stopped:
        go(store, arranger)
    assert stopped.value.code == "STAGE_INPUT_MISSING" and missing in stopped.value.message
    assert arranger.asked == []


def test_a_stage_run_for_a_book_that_is_not_an_album_is_refused(
    build_score: Callable[..., Score],
) -> None:
    novel = BookRun(
        "run-1", BookBrief(BookKind.NOVEL, "x", CAP), NovelRecipes().plan(), Budget(cap=CAP)
    )
    with pytest.raises(ApplicationError) as stopped:
        asyncio.run(stage(stocked(build_score), Arranger(), Genres()).execute(novel, 1))
    assert stopped.value.code == "STAGE_KIND_UNSUPPORTED"
