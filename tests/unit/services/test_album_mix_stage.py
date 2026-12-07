"""The mix stage: the voice the polish record chose and the band's stems become one recording, cut to the score's length."""

import asyncio
import json
from collections.abc import Sequence
from dataclasses import replace

import pytest
from album_fixtures import tracklist
from amazing_grace import amazing_grace

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.mix_master_interface import MixMasterInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.mix_stem import MixStem
from engineering_influence.models.music.rendered_audio import RenderedAudio
from engineering_influence.services.album_mix_stage_executor import AlbumMixStageExecutor
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.mix_levels import MixLevels
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.score_json import ScoreJson
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000
SECONDS = amazing_grace().seconds


class Mixer(MixMasterInterface):
    def __init__(self, status: int = 0, missing: bool = False) -> None:
        self.status = status
        self.missing = missing
        self.located = 0
        self.asked: list[tuple[list[MixStem], float]] = []

    def locate(self) -> str:
        self.located += 1
        if self.missing:
            raise ApplicationError(
                code="MASTERING_NOT_CONFIGURED", message="no ffmpeg", http_status=500
            )
        return "/usr/bin/ffmpeg"

    def mix(self, stems: Sequence[MixStem], seconds: float) -> RenderedAudio:
        self.asked.append((list(stems), seconds))
        if self.status:
            return RenderedAudio(self.status, b"", 0.0, "ffmpeg: bad filter\n" * 200)
        return RenderedAudio(0, b"mix of " + b"+".join(s.wav for s in stems), seconds, "")

    def master(self, wav: bytes, gain_db: float, true_peak_limit: float) -> RenderedAudio:
        raise AssertionError("the mix stage never masters")


def run_for() -> BookRun:
    return BookRun(
        "run-1",
        BookBrief(BookKind.ALBUM, "a long drive", CAP, album=AlbumSpec("pop", songs=2)),
        AlbumRecipes().plan(),
        Budget(cap=CAP),
        stage="mix",
    )


def stocked(
    songs: int = 2,
    polished: bool = False,
    omit: str = "",
    parts: Sequence[str] = ("piano", "drums", "bass"),
    record: bytes | None = None,
) -> InMemoryArtifactStore:
    """Every input of the stage, except the one named by ``omit``."""
    store = InMemoryArtifactStore()
    put = store.put
    store.put = lambda run, name, data: "" if name == omit else put(run, name, data)  # type: ignore[method-assign]
    store.put("run-1", "tracklist.md", tracklist(songs).encode())
    for n in range(1, songs + 1):
        score = replace(amazing_grace(), title=f"Song {n}")
        store.put("run-1", f"score/song_{n:02d}.json", ScoreJson().dumps(score).encode())
        store.put("run-1", f"stems/song_{n:02d}/vocal.wav", f"guide{n}".encode())
        # the polished take is stored whether or not the record says it passed
        store.put("run-1", f"stems/song_{n:02d}/vocal_polished.wav", f"polished{n}".encode())
        said = json.dumps({"song": n, "polished": polished}).encode() if record is None else record
        store.put("run-1", f"qc/polish_{n:02d}.json", said)
        for part in parts:
            store.put("run-1", f"stems/song_{n:02d}/{part}.wav", f"{part}{n}".encode())
    return store


def go(store: InMemoryArtifactStore, mixer: Mixer, run: BookRun | None = None) -> None:
    stage = AlbumMixStageExecutor(
        store, TracklistParser(ModelJson()), ScoreJson(), MixLevels(), mixer
    )
    asyncio.run(stage.execute(run or run_for(), 1))


def test_every_song_is_mixed_to_the_score_length_with_the_voice_first_and_each_part_at_its_level() -> (
    None
):
    store, mixer = stocked(), Mixer()
    go(store, mixer)
    stems, seconds = mixer.asked[0]
    assert seconds == SECONDS
    assert [(s.part, s.wav, s.gain_db) for s in stems] == [
        ("vocal", b"guide1", 0.0), ("bass", b"bass1", -6.0), ("drums", b"drums1", -6.0), ("piano", b"piano1", -9.0),
    ]  # fmt: skip
    assert store.get("run-1", "mix/song_01.wav") == b"mix of guide1+bass1+drums1+piano1"
    assert store.get("run-1", "mix/song_02.wav") is not None and len(mixer.asked) == 2


def test_the_polished_take_is_the_vocal_only_when_the_record_says_it_passed() -> None:
    kept, mixer = stocked(polished=True), Mixer()
    go(kept, mixer)
    assert mixer.asked[0][0][0].wav == b"polished1"
    rejected, mixer = stocked(polished=False), Mixer()
    go(rejected, mixer)  # vocal_polished.wav is stored, and unused
    assert mixer.asked[0][0][0].wav == b"guide1"


def test_the_two_vocal_files_are_never_mixed_in_as_band_parts() -> None:
    mixer = Mixer()
    go(stocked(songs=1), mixer)
    assert [s.part for s in mixer.asked[0][0]].count("vocal") == 1
    assert "vocal_polished" not in [s.part for s in mixer.asked[0][0]]


def test_a_song_with_a_mix_is_not_mixed_again_and_the_mixer_is_not_even_asked_when_all_are_done() -> (
    None
):
    store, mixer = stocked(), Mixer()
    go(store, mixer)
    again = Mixer()
    go(store, again)
    assert again.asked == [] and again.located == 0
    middle = stocked()
    middle.put("run-1", "mix/song_01.wav", b"old")
    last = Mixer()
    go(middle, last)
    assert len(last.asked) == 1 and middle.get("run-1", "mix/song_01.wav") == b"old"


def test_a_missing_ffmpeg_stops_the_stage_before_any_stem_is_read() -> None:
    store, mixer = stocked(), Mixer(missing=True)
    with pytest.raises(ApplicationError) as error:
        go(store, mixer)
    assert error.value.code == "MASTERING_NOT_CONFIGURED" and mixer.asked == []
    assert store.get("run-1", "mix/song_01.wav") is None


@pytest.mark.parametrize(
    "omit",
    [
        "tracklist.md",
        "score/song_01.json",
        "qc/polish_01.json",
        "stems/song_01/vocal.wav",
    ],
)
def test_a_missing_input_stops_the_stage_and_says_which(omit: str) -> None:
    with pytest.raises(ApplicationError) as error:
        go(stocked(omit=omit), Mixer())
    assert error.value.code == "STAGE_INPUT_MISSING" and omit in error.value.message


def test_a_polished_take_the_record_praises_but_the_store_lacks_is_missing() -> None:
    with pytest.raises(ApplicationError) as error:
        go(stocked(polished=True, omit="stems/song_01/vocal_polished.wav"), Mixer())
    assert error.value.code == "STAGE_INPUT_MISSING" and "vocal_polished.wav" in error.value.message


@pytest.mark.parametrize("record", [b"not json", b"{}", b"[]"])
def test_a_polish_record_that_cannot_be_read_stops_the_stage(record: bytes) -> None:
    with pytest.raises(ApplicationError) as error:
        go(stocked(songs=1, record=record), Mixer())
    assert error.value.code == "STAGE_INPUT_MISSING" and "polish_01.json" in error.value.message


def test_a_song_with_no_band_stems_stops_the_stage() -> None:
    with pytest.raises(ApplicationError) as error:
        go(stocked(parts=()), Mixer())
    assert error.value.code == "STAGE_INPUT_MISSING" and "song 1" in error.value.message


def test_a_mix_that_fails_names_the_song_and_quotes_the_logs_tail_and_stores_nothing_for_it() -> (
    None
):
    store = stocked()
    with pytest.raises(ApplicationError) as error:
        go(store, Mixer(status=1))
    assert error.value.code == "STAGE_OUTPUT_INVALID" and "song 1" in error.value.message
    assert len(error.value.message) < 1_700
    assert store.get("run-1", "mix/song_01.wav") is None


def test_a_run_that_is_not_an_album_is_refused() -> None:
    novel = BookRun(
        "run-1", BookBrief(BookKind.NOVEL, "a heist", CAP), NovelRecipes().plan(), Budget(cap=CAP)
    )
    with pytest.raises(ApplicationError) as error:
        go(stocked(), Mixer(), novel)
    assert error.value.code == "STAGE_KIND_UNSUPPORTED"


def test_a_polished_value_that_is_not_true_means_the_guide_is_the_vocal() -> None:
    mixer = Mixer()
    go(stocked(songs=1, record=b'{"polished": "yes"}'), mixer)
    assert mixer.asked[0][0][0].wav == b"guide1"
