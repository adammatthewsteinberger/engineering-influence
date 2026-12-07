"""The polish_vocals stage: a polished take replaces the guide only if it passes the checks, and the guide is kept otherwise."""

import asyncio
import json
import math
from hashlib import sha256

import pytest
from album_fixtures import GENRES, tracklist
from amazing_grace import amazing_grace

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.errors.spend_consent_needed_error import SpendConsentNeededError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.vocal_measurer_interface import VocalMeasurerInterface
from engineering_influence.interfaces.vocal_polish_interface import VocalPolishInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.pitch_track import PitchTrack
from engineering_influence.models.music.rendered_audio import RenderedAudio
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.vocal_measure import VocalMeasure
from engineering_influence.models.music.vocal_verdict import VocalVerdict
from engineering_influence.services.album_polish_vocals_stage_executor import (
    AlbumPolishVocalsStageExecutor,
)
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.vocal_gate_interface import VocalGateInterface
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.score_json import ScoreJson
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000
MEASURE = VocalMeasure(PitchTrack(0.01, (100.0,)), "words", (1.0,))


class Polisher(VocalPolishInterface):
    def __init__(self, status: int = 0, missing: bool = False) -> None:
        self.status = status
        self.missing = missing
        self.asked: list[tuple[bytes, str, str, int]] = []
        self.located = 0

    def locate(self) -> str:
        self.located += 1
        if self.missing:
            raise ApplicationError(
                code="VOCAL_TOOL_NOT_FOUND", message="no polish", http_status=500
            )
        return "/usr/bin/polish"

    def polish(self, guide: bytes, lyrics: str, style: str, seed: int) -> RenderedAudio:
        self.asked.append((guide, lyrics, style, seed))
        if self.status:
            return RenderedAudio(self.status, b"", 0.0, "engine: out of memory\n" * 100)
        return RenderedAudio(0, b"polished " + guide, 9.0, "")


class Measurer(VocalMeasurerInterface):
    def __init__(self, broken: bool = False, missing: bool = False) -> None:
        self.broken = broken
        self.missing = missing
        self.asked: list[bytes] = []
        self.located = 0

    def locate(self) -> str:
        self.located += 1
        if self.missing:
            raise ApplicationError(code="VOCAL_TOOL_NOT_FOUND", message="no qc", http_status=500)
        return "/usr/bin/qc"

    def measure(self, wav: bytes) -> VocalMeasure:
        self.asked.append(wav)
        if self.broken:
            raise ApplicationError(
                code="STAGE_OUTPUT_INVALID", message="the tool said:\nbad wav", http_status=422
            )
        return MEASURE


class Gate(VocalGateInterface):
    def __init__(self, passes: bool = True) -> None:
        self.passes = passes
        self.judged: list[tuple[Score, VocalMeasure, VocalMeasure]] = []

    def lyric(self, score: Score) -> str:
        return f"words of {score.title}"

    def judge(self, score: Score, guide: VocalMeasure, take: VocalMeasure) -> VocalVerdict:
        self.judged.append((score, guide, take))
        if self.passes:
            return VocalVerdict(True, 0.9, 0.05, 0.1, ())
        return VocalVerdict(False, 0.5, 0.05, 0.1, ("too few notes",))


def run_for(cap: int = CAP) -> BookRun:
    return BookRun(
        "run-1",
        BookBrief(BookKind.ALBUM, "a long drive", cap, album=AlbumSpec("pop", songs=2)),
        AlbumRecipes().plan(),
        Budget(cap=cap),
        stage="polish_vocals",
    )


def stocked(songs: int = 2, omit: str = "") -> InMemoryArtifactStore:
    """Every input of the stage, except the one named by ``omit``."""
    store = InMemoryArtifactStore()
    put = store.put
    store.put = lambda run, name, data: "" if name == omit else put(run, name, data)  # type: ignore[method-assign]
    store.put("run-1", "tracklist.md", tracklist(songs).encode())
    for n in range(1, songs + 1):
        store.put("run-1", f"stems/song_{n:02d}/vocal.wav", f"guide {n}".encode())
        from dataclasses import replace

        score = replace(amazing_grace(), title=f"Song {n}")
        store.put("run-1", f"score/song_{n:02d}.json", ScoreJson().dumps(score).encode())
    return store


def stage(
    store: InMemoryArtifactStore,
    polisher: Polisher | None,
    measurer: Measurer | None,
    gate: Gate | None = None,
    price: int = 0,
) -> AlbumPolishVocalsStageExecutor:
    return AlbumPolishVocalsStageExecutor(
        store,
        TracklistParser(ModelJson()),
        ScoreJson(),
        GENRES,
        gate or Gate(),
        polisher,
        measurer,
        price,
    )


def go(
    store: InMemoryArtifactStore, *args: object, run: BookRun | None = None, **more: object
) -> None:
    asyncio.run(stage(store, *args, **more).execute(run or run_for(), 1))  # type: ignore[arg-type]


def record(store: InMemoryArtifactStore, n: int) -> dict[str, object]:
    return json.loads(store.get("run-1", f"qc/polish_{n:02d}.json") or b"")  # type: ignore[no-any-return]


def test_a_take_that_passes_replaces_the_guide_and_the_record_says_how_well() -> None:
    store, polisher, measurer, gate = stocked(), Polisher(), Measurer(), Gate()
    go(store, polisher, measurer, gate)
    assert store.get("run-1", "stems/song_01/vocal_polished.wav") == b"polished guide 1"
    seed = int.from_bytes(sha256(b"run-1:1:polish").digest()[:4], "big")
    assert polisher.asked[0] == (b"guide 1", "words of Song 1", "Pop", seed)
    assert measurer.asked[:2] == [b"guide 1", b"polished guide 1"]
    assert record(store, 1) == {
        "song": 1, "polished": True, "reasons": [], "within_cents": 0.9,
        "word_error_rate": 0.05, "voice_drift": 0.1, "seed": seed,
    }  # fmt: skip
    assert polisher.asked[1][3] != seed


def test_a_take_that_fails_the_checks_is_not_stored_and_the_reasons_are() -> None:
    store = stocked()
    go(store, Polisher(), Measurer(), Gate(passes=False))
    assert store.get("run-1", "stems/song_01/vocal_polished.wav") is None
    assert record(store, 1)["polished"] is False and record(store, 1)["reasons"] == [
        "too few notes"
    ]


def test_a_polish_engine_that_fails_keeps_the_guide_and_does_not_stop_the_run() -> None:
    store, measurer = stocked(), Measurer()
    go(store, Polisher(status=1), measurer)
    reasons = record(store, 2)["reasons"]
    assert record(store, 2)["polished"] is False
    assert isinstance(reasons, list) and reasons[0].startswith("the polish engine failed: ")
    assert len(reasons[0]) < 600 and measurer.asked == []


def test_checks_that_cannot_run_keep_the_guide_and_say_why() -> None:
    store = stocked()
    go(store, Polisher(), Measurer(broken=True))
    reasons = record(store, 1)["reasons"]
    assert record(store, 1)["polished"] is False
    assert (
        isinstance(reasons, list)
        and "the checks could not run" in reasons[0]
        and "bad wav" in reasons[0]
    )
    assert store.get("run-1", "stems/song_01/vocal_polished.wav") is None


@pytest.mark.parametrize("which", ["polisher", "measurer", "both"])
def test_without_a_polish_engine_or_its_checks_every_song_keeps_its_guide_and_nothing_is_read(
    which: str,
) -> None:
    store = stocked(omit="score/song_02.json")
    polisher = None if which != "measurer" else Polisher()
    measurer = None if which != "polisher" else Measurer()
    go(store, polisher, measurer, price=10**9)
    for n in (1, 2):
        assert record(store, n)["polished"] is False
        assert "EI_VOCAL_POLISH" in str(record(store, n)["reasons"])
    assert store.get("run-1", "stems/song_01/vocal_polished.wav") is None
    if polisher is not None:
        assert polisher.located == 0 and polisher.asked == []


def test_a_song_with_a_record_is_not_polished_again_and_nothing_is_located_when_all_are_done() -> (
    None
):
    store, polisher, measurer = stocked(), Polisher(), Measurer()
    store.put("run-1", "qc/polish_01.json", b'{"song": 1}')
    go(store, polisher, measurer)
    assert [a[0] for a in polisher.asked] == [b"guide 2"]
    store2 = stocked()
    for n in (1, 2):
        store2.put("run-1", f"qc/polish_{n:02d}.json", b"{}")
    again = Polisher()
    go(store2, again, Measurer())
    assert again.located == 0


@pytest.mark.parametrize("tool", ["polisher", "measurer"])
def test_a_missing_tool_stops_the_stage_before_anything_is_read_or_polished(tool: str) -> None:
    store = stocked(omit="stems/song_01/vocal.wav")
    polisher, measurer = Polisher(missing=tool == "polisher"), Measurer(missing=tool == "measurer")
    with pytest.raises(ApplicationError) as error:
        go(store, polisher, measurer)
    assert error.value.code == "VOCAL_TOOL_NOT_FOUND" and polisher.asked == []


@pytest.mark.parametrize("omit", ["tracklist.md", "stems/song_02/vocal.wav", "score/song_02.json"])
def test_a_missing_input_stops_the_stage_naming_it(omit: str) -> None:
    polisher = Polisher()
    with pytest.raises(ApplicationError) as error:
        go(stocked(omit=omit), polisher, Measurer())
    assert error.value.code == "STAGE_INPUT_MISSING" and omit in error.value.message
    assert polisher.asked == []


def test_polishing_that_does_not_fit_the_budget_waits_for_consent_before_anything_is_polished() -> (
    None
):
    store, polisher = stocked(), Polisher()
    with pytest.raises(SpendConsentNeededError) as waiting:
        go(store, polisher, Measurer(), price=1_000_000)
    assert waiting.value.requested_micro_usd == math.ceil(2 * 10.714285714285714 * 1_000_000) - CAP
    assert polisher.asked == [] and store.get("run-1", "qc/polish_01.json") is None


def test_only_the_songs_still_to_polish_are_priced_and_a_free_engine_is_never_priced() -> None:
    store = stocked()
    store.put("run-1", "qc/polish_01.json", b"{}")
    go(store, Polisher(), Measurer(), price=400_000)
    assert record(store, 2)["polished"] is True
    go(stocked(), Polisher(), Measurer(), price=0, run=run_for(cap=1))


def test_a_run_that_is_not_an_album_is_refused() -> None:
    novel = BookRun(
        "run-1", BookBrief(BookKind.NOVEL, "a heist", CAP), NovelRecipes().plan(), Budget(cap=CAP)
    )
    with pytest.raises(ApplicationError) as error:
        asyncio.run(stage(stocked(), Polisher(), Measurer()).execute(novel, 1))
    assert error.value.code == "STAGE_KIND_UNSUPPORTED"


def test_a_run_that_stopped_after_storing_the_take_judges_that_take_and_does_not_polish_again() -> (
    None
):
    store, polisher, measurer = stocked(), Polisher(), Measurer()
    store.put("run-1", "stems/song_01/vocal_polished.wav", b"first attempt's take")
    go(store, polisher, measurer)
    assert [a[0] for a in polisher.asked] == [b"guide 2"]
    assert measurer.asked[:2] == [b"guide 1", b"first attempt's take"]
    assert record(store, 1)["polished"] is True
    assert store.get("run-1", "stems/song_01/vocal_polished.wav") == b"first attempt's take"


def test_a_stored_take_that_now_fails_the_checks_is_recorded_as_not_polished() -> None:
    store = stocked()
    store.put("run-1", "stems/song_01/vocal_polished.wav", b"old take")
    go(store, Polisher(), Measurer(), Gate(passes=False))
    assert record(store, 1)["polished"] is False and record(store, 1)["reasons"] == [
        "too few notes"
    ]
