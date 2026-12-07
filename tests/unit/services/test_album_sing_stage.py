"""The sing stage: each stored score becomes a script, which the cast voice sings into a vocal stem."""

import asyncio
import json
import math
from dataclasses import replace

import pytest
from album_fixtures import tracklist
from amazing_grace import amazing_grace

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.errors.spend_consent_needed_error import SpendConsentNeededError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.singer_interface import SingerInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.rendered_audio import RenderedAudio
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.voice import Voice
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.album_sing_stage_executor import AlbumSingStageExecutor
from engineering_influence.services.interfaces.diff_singer_script_interface import (
    DiffSingerScriptInterface,
)
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.score_json import ScoreJson
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000


class Script(DiffSingerScriptInterface):
    def __init__(self, refuse: bool = False) -> None:
        self.refuse = refuse

    def write(self, score: Score) -> str:
        if self.refuse:
            raise ApplicationError(
                code="SCORE_UNWRITABLE",
                message="the dictionary does not know 'zzz'",
                http_status=422,
            )
        return f"script of {score.title}"


class Singer(SingerInterface):
    """Sings every script as a WAV named for it, unless told to reject one."""

    def __init__(self, reject: str | None = None) -> None:
        self.reject = reject
        self.asked: list[tuple[str, Voice]] = []
        self.required: list[Voice] = []

    def locate(self) -> str:
        return "/opt/venv/bin/python"

    def require(self, voice: Voice) -> None:
        self.required.append(voice)
        if voice.mode == "missing":
            raise ApplicationError(
                code="SINGER_NOT_FOUND", message="not installed", http_status=500
            )

    def sing(self, script: str, voice: Voice) -> RenderedAudio:
        self.asked.append((script, voice))
        if script == self.reject:
            return RenderedAudio(1, b"", 0.0, "infer.py: error\nbad flag")
        return RenderedAudio(0, b"wav of " + script.encode(), 9.5, "")


def run_for(cap: int = CAP) -> BookRun:
    return BookRun(
        "run-1",
        BookBrief(BookKind.ALBUM, "a long drive", cap, album=AlbumSpec("pop", songs=2)),
        AlbumRecipes().plan(),
        Budget(cap=cap),
        stage="sing",
    )


def stocked(
    songs: int = 2, voices: dict[str, str] | None = None, omit: str = ""
) -> InMemoryArtifactStore:
    """Every input of the stage, except the one named by ``omit``."""
    store = InMemoryArtifactStore()
    put = store.put
    store.put = lambda run, name, data: "" if name == omit else put(run, name, data)  # type: ignore[method-assign]
    store.put("run-1", "tracklist.md", tracklist(songs).encode())
    cast = voices or {
        str(n): "lem_ds25:civet" if n == 1 else "lem_ds25:quoll" for n in range(1, songs + 1)
    }
    store.put(
        "run-1",
        "cast.json",
        json.dumps({"voices": [{"song": int(n), "voice": v} for n, v in cast.items()]}).encode(),
    )
    for n in range(1, songs + 1):
        score = replace(amazing_grace(), title=f"Song {n}")
        store.put("run-1", f"score/song_{n:02d}.json", ScoreJson().dumps(score).encode())
    return store


def stage(
    store: InMemoryArtifactStore, singer: Singer, price: int = 0, script: Script | None = None
) -> AlbumSingStageExecutor:
    return AlbumSingStageExecutor(
        store, TracklistParser(ModelJson()), ScoreJson(), script or Script(), singer, price
    )


def go(
    store: InMemoryArtifactStore, singer: Singer, price: int = 0, run: BookRun | None = None
) -> None:
    asyncio.run(stage(store, singer, price).execute(run or run_for(), 1))


def refused(
    store: InMemoryArtifactStore, singer: Singer, code: str, **more: object
) -> ApplicationError:
    with pytest.raises(ApplicationError) as error:
        asyncio.run(stage(store, singer, **more).execute(run_for(), 1))  # type: ignore[arg-type]
    assert error.value.code == code
    return error.value


def test_every_song_is_sung_by_its_cast_voice_in_tracklist_order() -> None:
    store, singer = stocked(), Singer()
    go(store, singer)
    assert singer.asked == [
        ("script of Song 1", Voice("lem_ds25", "civet")),
        ("script of Song 2", Voice("lem_ds25", "quoll")),
    ]
    assert store.get("run-1", "stems/song_02/vocal.wav") == b"wav of script of Song 2"


def test_the_script_and_a_record_of_the_singing_are_stored_with_the_stem() -> None:
    store = stocked()
    go(store, Singer())
    assert store.get("run-1", "ds/song_01.ds") == b"script of Song 1"
    check = json.loads(store.get("run-1", "qc/vocal_01.json") or b"")
    assert check == {
        "song": 1,
        "voice": "lem_ds25:civet",
        "score_seconds": 10.714,
        "sung_seconds": 9.5,
    }


def test_a_song_with_a_stored_vocal_is_not_sung_again() -> None:
    store, singer = stocked(), Singer()
    store.put("run-1", "stems/song_01/vocal.wav", b"first take")
    go(store, singer)
    assert [s for s, _ in singer.asked] == ["script of Song 2"]
    assert store.get("run-1", "stems/song_01/vocal.wav") == b"first take"


def test_when_every_vocal_is_stored_nothing_is_read_or_sung() -> None:
    singer = Singer()
    store = stocked(omit="cast.json")
    for n in (1, 2):
        store.put("run-1", f"stems/song_{n:02d}/vocal.wav", b"x")
    go(store, singer)
    assert singer.asked == []


def test_a_song_the_singer_rejects_stops_the_stage_and_keeps_the_songs_already_sung() -> None:
    store, singer = stocked(), Singer(reject="script of Song 2")
    error = refused(store, singer, "STAGE_OUTPUT_INVALID")
    assert "song 2" in error.message and "lem_ds25:quoll" in error.message
    assert error.message.endswith("infer.py: error\nbad flag")
    assert store.get("run-1", "stems/song_01/vocal.wav") is not None
    assert store.get("run-1", "stems/song_02/vocal.wav") is None
    assert store.get("run-1", "qc/vocal_02.json") is None


def test_a_resume_after_a_failure_sings_only_the_rest() -> None:
    store = stocked()
    refused(store, Singer(reject="script of Song 2"), "STAGE_OUTPUT_INVALID")
    again = Singer()
    go(store, again)
    assert [s for s, _ in again.asked] == ["script of Song 2"]


def test_a_free_engine_never_asks_for_consent() -> None:
    go(stocked(), Singer(), price=0, run=run_for(cap=1))


def test_singing_that_does_not_fit_the_budget_waits_for_consent_before_anything_is_sung() -> None:
    store, singer = stocked(), Singer()
    with pytest.raises(SpendConsentNeededError) as waiting:
        go(store, singer, price=1_000_000)
    assert waiting.value.requested_micro_usd == math.ceil(2 * 10.714285714285714 * 1_000_000) - CAP
    assert singer.asked == [] and store.get("run-1", "ds/song_01.ds") is None


def test_only_the_songs_still_to_sing_are_priced() -> None:
    store, singer = stocked(), Singer()
    store.put("run-1", "stems/song_01/vocal.wav", b"x")
    go(
        store, singer, price=400_000
    )  # 10.7 s at 0.40 USD a second fits the 5 USD cap; two songs would not
    assert len(singer.asked) == 1


def test_an_unsingable_word_stops_the_stage_naming_the_song_before_any_spend() -> None:
    singer = Singer()
    error = refused(stocked(), singer, "SCORE_UNWRITABLE", script=Script(refuse=True))
    assert error.message == "song 1 cannot be sung: the dictionary does not know 'zzz'"
    assert error.http_status == 422
    assert singer.asked == []


@pytest.mark.parametrize(
    "voices", [{"1": "lem_ds25:civet"}, {"1": "lem_ds25:civet", "2": "lem_ds25"}]
)
def test_a_song_with_no_voice_in_the_cast_is_refused(voices: dict[str, str]) -> None:
    error = refused(stocked(voices=voices), Singer(), "STAGE_INPUT_MISSING")
    assert "song 2" in error.message


@pytest.mark.parametrize("missing", ["tracklist.md", "cast.json", "score/song_02.json"])
def test_a_missing_input_stops_the_stage_naming_it(missing: str) -> None:
    error = refused(stocked(omit=missing), Singer(), "STAGE_INPUT_MISSING")
    assert missing in error.message


def test_a_run_that_is_not_an_album_is_refused() -> None:
    novel = BookRun(
        "run-1", BookBrief(BookKind.NOVEL, "a heist", CAP), NovelRecipes().plan(), Budget(cap=CAP)
    )
    with pytest.raises(ApplicationError) as error:
        asyncio.run(stage(stocked(), Singer()).execute(novel, 1))
    assert error.value.code == "STAGE_KIND_UNSUPPORTED"


def test_every_voice_is_checked_as_installed_before_any_song_is_sung() -> None:
    singer = Singer()
    error = refused(
        stocked(voices={"1": "lem_ds25:civet", "2": "lem_ds25:missing"}), singer, "SINGER_NOT_FOUND"
    )
    assert error.http_status == 500
    assert singer.asked == [] and len(singer.required) == 2


@pytest.mark.parametrize(
    "cast", [b"not json", b"{}", b'{"voices": [{"voice": "a:b"}]}', b'{"voices": 3}']
)
def test_a_cast_that_is_not_the_cast_stages_document_is_refused_with_a_code(cast: bytes) -> None:
    store = InMemoryArtifactStore()
    ok = stocked()
    for name in ("tracklist.md", "score/song_01.json", "score/song_02.json"):
        store.put("run-1", name, ok.get("run-1", name) or b"")
    store.put("run-1", "cast.json", cast)
    error = refused(store, Singer(), "STAGE_INPUT_MISSING")
    assert "cast.json" in error.message


def test_a_song_number_written_as_text_in_the_cast_still_finds_its_voice() -> None:
    store = stocked()
    cast = InMemoryArtifactStore()
    for name in store.names("run-1"):
        if name != "cast.json":
            cast.put("run-1", name, store.get("run-1", name) or b"")
    cast.put(
        "run-1",
        "cast.json",
        json.dumps(
            {"voices": [{"song": "1", "voice": "a:b"}, {"song": "2", "voice": "a:c"}]}
        ).encode(),
    )
    singer = Singer()
    go(cast, singer)
    assert [v for _, v in singer.asked] == [Voice("a", "b"), Voice("a", "c")]
