"""The master stage: each mix is set to streaming loudness under the true-peak ceiling, and the gate decides whether it may go on."""

import asyncio
import json
from collections.abc import Sequence

import pytest
from album_fixtures import tracklist

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.audio_inspector_interface import AudioInspectorInterface
from engineering_influence.interfaces.loudness_meter_interface import LoudnessMeterInterface
from engineering_influence.interfaces.mix_master_interface import MixMasterInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.audio_facts import AudioFacts
from engineering_influence.models.music.loudness_measurement import LoudnessMeasurement
from engineering_influence.models.music.mix_stem import MixStem
from engineering_influence.models.music.rendered_audio import RenderedAudio
from engineering_influence.services.album_master_stage_executor import AlbumMasterStageExecutor
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.mastering_gate import MasteringGate
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000


class Studio(MixMasterInterface, LoudnessMeterInterface, AudioInspectorInterface):
    """One fake for the three tools: a mix of song N is quiet at ``quiet[N]`` LUFS, mastering adds the gain asked for and a
    limiter takes ``bite`` of it back; the readings are what a meter and an inspector would say of those numbers."""

    def __init__(
        self,
        quiet: dict[int, float] | None = None,
        bite: float = 0.0,
        peak: float = -2.0,
        short_term: float = -10.0,
        status: int = 0,
        missing: bool = False,
        facts: dict[bytes, AudioFacts] | None = None,
        broken: str = "",
    ) -> None:
        self.quiet = quiet or {1: -20.0, 2: -20.0}
        self.bite = bite
        self.peak = peak
        self.short_term = short_term
        self.status = status
        self.missing = missing
        self.facts = facts or {}
        self.broken = broken
        self.located = 0
        self.gains: list[tuple[int, float, float]] = []

    def locate(self) -> str:
        self.located += 1
        if self.missing:
            raise ApplicationError(
                code="MASTERING_NOT_CONFIGURED", message="no ffmpeg", http_status=500
            )
        return "/usr/bin/ffmpeg"

    def mix(self, stems: Sequence[MixStem], seconds: float) -> RenderedAudio:
        raise AssertionError("the master stage never mixes")

    def master(self, wav: bytes, gain_db: float, true_peak_limit: float) -> RenderedAudio:
        self.gains.append((int(wav[3:]), gain_db, true_peak_limit))
        if self.status:
            return RenderedAudio(self.status, b"", 0.0, "ffmpeg: no limiter\n" * 200)
        return RenderedAudio(0, b"master" + wav[3:] + b"@" + str(gain_db).encode(), 10.0, "")

    def measure(self, wav: bytes) -> LoudnessMeasurement:
        if self.broken == "meter":
            raise ApplicationError(
                code="STAGE_OUTPUT_INVALID", message="ffmpeg could not measure", http_status=422
            )
        if wav.startswith(b"mix"):
            return LoudnessMeasurement(self.quiet[int(wav[3:])], -8.0, -15.0)
        song, _, gain = wav[6:].partition(b"@")
        integrated = self.quiet[int(song)] + float(gain) - self.bite
        return LoudnessMeasurement(integrated, self.peak, self.short_term)

    def inspect(self, wav: bytes) -> AudioFacts:
        if self.broken == "inspector":
            raise ApplicationError(
                code="STAGE_OUTPUT_INVALID", message="not a WAV", http_status=422
            )
        return self.facts.get(wav) or AudioFacts(10.0, 44100, 2, 0.5, 0, 0.0, 0)


def run_for() -> BookRun:
    return BookRun(
        "run-1",
        BookBrief(BookKind.ALBUM, "a long drive", CAP, album=AlbumSpec("pop", songs=2)),
        AlbumRecipes().plan(),
        Budget(cap=CAP),
        stage="master",
    )


def stocked(songs: int = 2, omit: str = "") -> InMemoryArtifactStore:
    store = InMemoryArtifactStore()
    put = store.put
    store.put = lambda run, name, data: "" if name == omit else put(run, name, data)  # type: ignore[method-assign]
    store.put("run-1", "tracklist.md", tracklist(songs).encode())
    for n in range(1, songs + 1):
        store.put("run-1", f"mix/song_{n:02d}.wav", f"mix{n}".encode())
    return store


def go(
    store: InMemoryArtifactStore,
    studio: Studio,
    run: BookRun | None = None,
    gate: MasteringGate | None = None,
) -> None:
    stage = AlbumMasterStageExecutor(
        store, TracklistParser(ModelJson()), studio, studio, studio, gate or MasteringGate()
    )
    asyncio.run(stage.execute(run or run_for(), 1))


def record(store: InMemoryArtifactStore, name: str) -> dict[str, object]:
    return json.loads(store.get("run-1", name) or b"")  # type: ignore[no-any-return]


def test_each_mix_is_raised_to_the_target_and_stored_with_a_record_of_what_was_measured() -> None:
    store, studio = stocked(), Studio()
    go(store, studio)
    assert studio.gains == [(1, 6.0, -1.0), (2, 6.0, -1.0)]
    assert store.get("run-1", "masters/song_01.wav") == b"master1@6.0"
    assert record(store, "qc/master_01.json") == {
        "song": 1, "gain_db": 6.0, "seconds": 10.0, "integrated": -14.0,
        "true_peak": -2.0, "short_term_max": -10.0, "warnings": [],
    }  # fmt: skip


def test_a_limiter_that_took_loudness_back_is_given_the_gain_it_took_once_more() -> None:
    store, studio = stocked(songs=1), Studio(bite=1.0)
    go(store, studio)
    assert studio.gains == [(1, 6.0, -1.0), (1, 7.0, -1.0)]
    assert store.get("run-1", "masters/song_01.wav") == b"master1@7.0"
    assert record(store, "qc/master_01.json")["integrated"] == -14.0


def test_a_second_pass_is_the_last_and_a_master_still_off_the_target_only_warns() -> None:
    class Stubborn(Studio):
        def measure(self, wav: bytes) -> LoudnessMeasurement:
            if wav.startswith(b"mix"):
                return super().measure(wav)
            return LoudnessMeasurement(-12.0, -2.0, -10.0)  # however hard it is pushed

    store, studio = stocked(songs=1), Stubborn()
    go(store, studio)
    assert len(studio.gains) == 2
    warnings = record(store, "qc/master_01.json")["warnings"]
    assert [w["code"] for w in warnings] == ["LOUDNESS_OFF_TARGET"]  # type: ignore[index]
    assert store.get("run-1", "masters/song_01.wav") is not None


def test_a_gain_is_never_asked_past_the_range_the_limiter_can_make_sense_of() -> None:
    quiet, loud = Studio(quiet={1: -60.0, 2: -20.0}), Studio(quiet={1: 10.0, 2: -20.0})
    go(stocked(songs=1), quiet)
    go(stocked(songs=1), loud)
    assert (
        quiet.gains[0][1] == 24.0 and loud.gains[0][1] == -24.0
    )  # the first pass for the loud mix wants -24
    far = Studio(quiet={1: 30.0, 2: -20.0})
    go(stocked(songs=1), far)
    assert far.gains[0][1] == -30.0


def test_a_true_peak_over_the_ceiling_blocks_the_song_and_stores_nothing_of_it() -> None:
    store = stocked()
    with pytest.raises(ApplicationError) as error:
        go(store, Studio(peak=-0.4))
    assert error.value.code == "STAGE_OUTPUT_INVALID"
    assert "song 1 cannot be mastered" in error.value.message and "TRUE_PEAK" in error.value.message
    assert (
        store.get("run-1", "masters/song_01.wav") is None
        and store.get("run-1", "qc/master_01.json") is None
    )


def test_the_songs_already_mastered_are_kept_when_a_later_song_is_blocked() -> None:
    class Late(Studio):
        def inspect(self, wav: bytes) -> AudioFacts:
            clipped = wav.startswith(b"master2")
            return AudioFacts(10.0, 44100, 2, 1.0, 5 if clipped else 0, 0.0, 0)

    store = stocked()
    with pytest.raises(ApplicationError, match=r"(?s)song 2.*CLIPPING"):
        go(store, Late())
    assert store.get("run-1", "masters/song_01.wav") is not None
    assert store.get("run-1", "masters/song_02.wav") is None


def test_a_mix_with_bad_samples_or_long_silence_is_blocked_before_it_is_mastered() -> None:
    bad = AudioFacts(10.0, 44100, 2, 0.5, 0, 0.0, 7)
    studio = Studio(facts={b"mix1": bad})
    with pytest.raises(ApplicationError, match="NON_FINITE"):
        go(stocked(), studio)
    assert studio.gains == []


def test_warnings_are_recorded_and_do_not_stop_the_song() -> None:
    store = stocked(songs=1)
    go(store, Studio(short_term=-6.0))
    assert [w["code"] for w in record(store, "qc/master_01.json")["warnings"]] == [
        "OVER_COMPRESSED"
    ]  # type: ignore[index]
    assert store.get("run-1", "masters/song_01.wav") is not None


def test_the_albums_loudness_is_recorded_when_every_song_has_a_master_and_a_spread_warns() -> None:
    store = stocked()
    go(
        store, Studio(quiet={1: -20.0, 2: -21.6}, bite=0.0)
    )  # gain follows the quiet mix, so both land on target
    album = record(store, "qc/master_album.json")
    assert album == {"integrated": [-14.0, -14.0], "spread": 0.0, "warnings": []}

    class Spread(Studio):
        def measure(self, wav: bytes) -> LoudnessMeasurement:
            base = super().measure(wav)
            if wav.startswith(b"master2"):
                return LoudnessMeasurement(-14.0 - 0.9, base.true_peak, base.short_term_max)
            return (
                LoudnessMeasurement(-14.0 + 0.9 - 0.0, base.true_peak, base.short_term_max)
                if not wav.startswith(b"mix")
                else base
            )

    store = stocked()
    go(store, Spread())
    album = record(store, "qc/master_album.json")
    assert album["spread"] == 1.8 and [w["code"] for w in album["warnings"]] == [
        "ALBUM_LOUDNESS_SPREAD"
    ]  # type: ignore[index]


def test_a_song_with_a_master_is_left_alone_and_the_tools_are_not_asked_when_all_are_done() -> None:
    store, studio = stocked(), Studio()
    go(store, studio)
    again = Studio()
    go(store, again)
    assert again.gains == [] and again.located == 0
    half = stocked()
    half.put("run-1", "masters/song_01.wav", b"old")
    half.put("run-1", "qc/master_01.json", json.dumps({"song": 1, "integrated": -14.0}).encode())
    last = Studio()
    go(half, last)
    assert [g[0] for g in last.gains] == [2] and half.get("run-1", "masters/song_01.wav") == b"old"


def test_a_record_stored_before_a_crash_is_kept_and_the_song_is_mastered_again() -> None:
    store = stocked(songs=1)
    store.put("run-1", "qc/master_01.json", json.dumps({"song": 1, "integrated": -14.0}).encode())
    go(store, Studio())
    assert record(store, "qc/master_01.json") == {"song": 1, "integrated": -14.0}
    assert store.get("run-1", "masters/song_01.wav") is not None


def test_the_album_record_is_made_on_a_resume_that_has_no_songs_left_to_master() -> None:
    store = stocked()
    go(store, Studio())
    rebuilt = InMemoryArtifactStore()
    for name in store.names("run-1"):
        if name != "qc/master_album.json":
            rebuilt.put("run-1", name, store.get("run-1", name) or b"")
    go(rebuilt, Studio())
    assert record(rebuilt, "qc/master_album.json")["integrated"] == [-14.0, -14.0]


def test_a_missing_ffmpeg_stops_the_stage_before_anything_is_read() -> None:
    studio = Studio(missing=True)
    with pytest.raises(ApplicationError) as error:
        go(stocked(), studio)
    assert error.value.code == "MASTERING_NOT_CONFIGURED" and studio.gains == []


@pytest.mark.parametrize("omit", ["tracklist.md", "mix/song_02.wav"])
def test_a_missing_input_stops_the_stage_and_says_which(omit: str) -> None:
    with pytest.raises(ApplicationError) as error:
        go(stocked(omit=omit), Studio())
    assert error.value.code == "STAGE_INPUT_MISSING" and omit in error.value.message


def test_a_master_that_fails_names_the_song_and_quotes_a_bounded_log() -> None:
    with pytest.raises(ApplicationError) as error:
        go(stocked(), Studio(status=1))
    assert error.value.code == "STAGE_OUTPUT_INVALID" and "song 1" in error.value.message
    assert len(error.value.message) < 1_700


@pytest.mark.parametrize("broken", ["meter", "inspector"])
def test_a_tool_that_cannot_read_a_file_is_reported_with_the_song(broken: str) -> None:
    with pytest.raises(ApplicationError) as error:
        go(stocked(), Studio(broken=broken))
    assert error.value.code == "STAGE_OUTPUT_INVALID" and error.value.message.startswith("song 1:")


def test_a_gate_with_another_target_changes_the_gain() -> None:
    studio = Studio()
    go(stocked(songs=1), studio, gate=MasteringGate(-16.0, -2.0))
    assert studio.gains == [(1, 4.0, -2.0)]


def test_a_run_that_is_not_an_album_is_refused() -> None:
    novel = BookRun(
        "run-1", BookBrief(BookKind.NOVEL, "a heist", CAP), NovelRecipes().plan(), Budget(cap=CAP)
    )
    with pytest.raises(ApplicationError) as error:
        go(stocked(), Studio(), novel)
    assert error.value.code == "STAGE_KIND_UNSUPPORTED"
