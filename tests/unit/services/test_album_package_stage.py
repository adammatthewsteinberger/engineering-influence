"""The package stage: the files and papers of a release, resumable, with a manifest stored last."""

import asyncio
import hashlib
import json

import pytest
from album_fixtures import tracklist

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.album_tool_versions_interface import (
    AlbumToolVersionsInterface,
)
from engineering_influence.interfaces.release_encoder_interface import ReleaseEncoderInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.services.album_package_stage_executor import AlbumPackageStageExecutor
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.release_papers import ReleasePapers
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000


class Encoder(ReleaseEncoderInterface):
    def __init__(self, missing: bool = False, broken: str = "") -> None:
        self.missing = missing
        self.broken = broken
        self.located = 0
        self.made: list[tuple[str, bytes, dict[str, str]]] = []

    def locate(self) -> str:
        self.located += 1
        if self.missing:
            raise ApplicationError(
                code="MASTERING_NOT_CONFIGURED", message="no ffmpeg", http_status=500
            )
        return "/usr/bin/ffmpeg"

    def _make(self, kind: str, wav: bytes, tags: dict[str, str]) -> bytes:
        if self.broken == kind:
            raise ApplicationError(
                code="STAGE_OUTPUT_INVALID", message="ffmpeg said no", http_status=422
            )
        self.made.append((kind, wav, tags))
        return kind.encode() + b":" + wav

    def flac(self, wav: bytes, tags: dict[str, str]) -> bytes:  # type: ignore[override]
        return self._make("flac", wav, tags)

    def wav16(self, wav: bytes) -> bytes:
        return self._make("wav16", wav, {})

    def preview(self, wav: bytes, tags: dict[str, str]) -> bytes:  # type: ignore[override]
        return self._make("mp3", wav, tags)


class Versions(AlbumToolVersionsInterface):
    def versions(self) -> dict[str, str]:
        return {"ffmpeg": "v7", "lilypond": "unknown"}


def run_for(explicit: bool = False) -> BookRun:
    return BookRun(
        "run-1",
        BookBrief(
            BookKind.ALBUM, "a long drive", CAP, album=AlbumSpec("pop", songs=2, explicit=explicit)
        ),
        AlbumRecipes().plan(),
        Budget(cap=CAP),
        stage="package",
    )


def stocked(
    songs: int = 2, omit: str = "", replace: tuple[str, bytes] | None = None
) -> InMemoryArtifactStore:
    store = InMemoryArtifactStore()
    put = store.put
    swapped = {} if replace is None else {replace[0]: replace[1]}
    store.put = lambda run, name, data: (
        "" if name == omit else put(run, name, swapped.get(name, data))
    )  # type: ignore[method-assign]
    store.put("run-1", "tracklist.md", tracklist(songs).encode())
    store.put("run-1", "concept.md", b'{"title": "Long Drive"}')
    cast = {
        "voices": [
            {"song": n, "title": f"Song {n}", "voice": "lem:civet"} for n in range(1, songs + 1)
        ],
        "credits": ["Vocal: Lem"],
    }
    store.put("run-1", "cast.json", json.dumps(cast).encode())
    store.put("run-1", "release/cover.jpg", b"cover")
    for n in range(1, songs + 1):
        store.put("run-1", f"masters/song_{n:02d}.wav", f"master{n}".encode())
        store.put(
            "run-1",
            f"qc/master_{n:02d}.json",
            json.dumps({"song": n, "seconds": 100.0 + n}).encode(),
        )
    store.put("run-1", "qc/master_album.json", b'{"spread": 0.0}')
    return store


def go(store: InMemoryArtifactStore, encoder: Encoder, run: BookRun | None = None) -> None:
    stage = AlbumPackageStageExecutor(
        store,
        TracklistParser(ModelJson()),
        ModelJson(),
        encoder,
        Versions(),
        ReleasePapers(),
        "9.9",
    )
    asyncio.run(stage.execute(run or run_for(), 1))


def load(store: InMemoryArtifactStore, name: str) -> dict[str, object]:
    return json.loads(store.get("run-1", name) or b"")  # type: ignore[no-any-return]


def test_every_master_becomes_three_files_tagged_for_a_player() -> None:
    store, encoder = stocked(), Encoder()
    go(store, encoder)
    assert store.get("run-1", "release/audio/song_01.flac") == b"flac:master1"
    assert store.get("run-1", "release/audio/song_02_16bit.wav") == b"wav16:master2"
    assert store.get("run-1", "release/preview/song_01.mp3") == b"mp3:master1"
    tags = encoder.made[0][2]
    assert tags == {
        "title": "Song 1", "album": "Long Drive", "track": "1/2", "genre": "pop",
        "comment": "AI-generated lyrics, music and vocals",
    }  # fmt: skip


def test_the_papers_are_stored_and_the_manifest_lists_what_was_made_and_how() -> None:
    store = stocked()
    go(store, Encoder(), run_for(explicit=True))
    metadata = load(store, "release/metadata.json")
    assert metadata["tracks"][0]["seconds"] == 101.0 and metadata["album"]["explicit"] is True  # type: ignore[index]
    assert load(store, "release/ai_disclosure.json")["credits"] == ["Vocal: Lem"]
    manifest = load(store, "release/manifest.json")
    assert manifest["tools"] == {"ffmpeg": "v7", "lilypond": "unknown"}
    assert manifest["generated_by"] == "engineering-influence 9.9"
    files = manifest["files"]
    assert files["masters/song_01.wav"] == hashlib.sha256(b"master1").hexdigest()  # type: ignore[index]
    assert "release/manifest.json" not in files and "release/metadata.json" in files  # type: ignore[operator]
    assert "tracklist.md" not in files  # type: ignore[operator]
    assert manifest["qc"]["qc/master_01.json"] == {"song": 1, "seconds": 101.0}  # type: ignore[index]
    assert manifest["uploaded"] is False and manifest["human_listen_through"] is False


def test_a_packaged_album_is_left_alone() -> None:
    store = stocked()
    go(store, Encoder())
    again = Encoder()
    go(store, again)
    assert again.made == [] and again.located == 0


def test_a_run_that_stopped_part_way_encodes_only_what_is_missing_and_keeps_what_is_stored() -> (
    None
):
    store = stocked()
    store.put("run-1", "release/audio/song_01.flac", b"old")
    store.put("run-1", "release/audio/song_01_16bit.wav", b"old")
    store.put("run-1", "release/preview/song_01.mp3", b"old")
    store.put("run-1", "release/audio/song_02.flac", b"old")
    encoder = Encoder()
    go(store, encoder)
    assert sorted(kind for kind, _, _ in encoder.made) == ["mp3", "wav16"] and all(
        w == b"master2" for _, w, _ in encoder.made
    )
    assert store.get("run-1", "release/audio/song_02.flac") == b"old"


def test_a_run_that_stopped_after_its_papers_only_writes_the_manifest() -> None:
    done = stocked()
    go(done, Encoder())
    store = InMemoryArtifactStore()
    for name in done.names("run-1"):
        if name != "release/manifest.json":
            store.put("run-1", name, done.get("run-1", name) or b"")
    again = Encoder()
    go(store, again)
    assert again.made == [] and again.located == 0
    assert store.get("run-1", "release/manifest.json") == done.get("run-1", "release/manifest.json")


def test_a_missing_ffmpeg_stops_the_stage_before_any_file_is_made() -> None:
    store, encoder = stocked(), Encoder(missing=True)
    with pytest.raises(ApplicationError) as error:
        go(store, encoder)
    assert error.value.code == "MASTERING_NOT_CONFIGURED" and encoder.made == []
    assert store.get("run-1", "release/manifest.json") is None


@pytest.mark.parametrize("kind", ["flac", "wav16", "mp3"])
def test_an_encode_that_fails_names_the_song_and_leaves_no_manifest(kind: str) -> None:
    store = stocked()
    with pytest.raises(ApplicationError) as error:
        go(store, Encoder(broken=kind))
    assert error.value.code == "STAGE_OUTPUT_INVALID" and error.value.message.startswith("song 1:")
    assert store.get("run-1", "release/manifest.json") is None


@pytest.mark.parametrize(
    "omit",
    [
        "tracklist.md",
        "concept.md",
        "cast.json",
        "release/cover.jpg",
        "masters/song_02.wav",
        "qc/master_02.json",
    ],
)
def test_a_missing_input_stops_the_stage_and_says_which(omit: str) -> None:
    with pytest.raises(ApplicationError) as error:
        go(stocked(omit=omit), Encoder())
    assert error.value.code == "STAGE_INPUT_MISSING" and omit in error.value.message


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("cast.json", b"not json"),
        ("cast.json", b"{}"),
        ("cast.json", b'{"voices": [{"song": 1, "voice": "x"}], "credits": []}'),
        ("qc/master_01.json", b"[]"),
        ("qc/master_01.json", b'{"song": 1}'),
        ("qc/master_album.json", b"not json"),
    ],
)
def test_a_record_that_cannot_be_read_stops_the_stage_and_names_it(
    name: str, content: bytes
) -> None:
    with pytest.raises(ApplicationError) as error:
        go(stocked(replace=(name, content)), Encoder())
    assert (
        error.value.code == "STAGE_INPUT_MISSING" and f"cannot read {name}" in error.value.message
    )


def test_a_run_that_is_not_an_album_is_refused() -> None:
    novel = BookRun(
        "run-1", BookBrief(BookKind.NOVEL, "a heist", CAP), NovelRecipes().plan(), Budget(cap=CAP)
    )
    with pytest.raises(ApplicationError) as error:
        go(stocked(), Encoder(), novel)
    assert error.value.code == "STAGE_KIND_UNSUPPORTED"


def test_an_encoder_that_fails_for_another_reason_keeps_its_own_code() -> None:
    class Vanishing(Encoder):
        def preview(self, wav: bytes, tags: dict[str, str]) -> bytes:  # type: ignore[override]
            raise ApplicationError(
                code="MASTERING_NOT_CONFIGURED", message="ffmpeg went away", http_status=500
            )

    with pytest.raises(ApplicationError) as error:
        go(stocked(), Vanishing())
    assert error.value.code == "MASTERING_NOT_CONFIGURED"


def test_a_record_that_cannot_be_read_is_found_before_anything_is_encoded() -> None:
    store, encoder = stocked(), Encoder()
    store.put("run-1", "qc/vocal_01.json", b"not json")
    with pytest.raises(ApplicationError) as error:
        go(store, encoder)
    assert error.value.code == "STAGE_INPUT_MISSING" and "qc/vocal_01.json" in error.value.message
    assert encoder.made == [] and encoder.located == 0
