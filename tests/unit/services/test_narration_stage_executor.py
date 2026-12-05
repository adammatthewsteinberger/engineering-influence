# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).

"""NarrationStageExecutor: optional, default off, every chapter gated, the AI disclosure in the manifest."""

import asyncio
import io
import json
import math
import wave
from array import array
from collections.abc import Sequence
from typing import Any

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.narrator_interface import NarratorInterface
from engineering_influence.models.audiobook_part import AudiobookPart
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.narration import Narration
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.services.dash_rewriter import DashRewriter
from engineering_influence.services.interfaces.audiobook_packager_interface import (
    AudiobookPackagerInterface,
)
from engineering_influence.services.metadata_parser import MetadataParser
from engineering_influence.services.narration_gate import NarrationGate
from engineering_influence.services.narration_stage_executor import NarrationStageExecutor
from engineering_influence.services.narration_text import NarrationText
from engineering_influence.services.nonfiction_recipes import NonfictionRecipes
from engineering_influence.services.outline_parser import OutlineParser

RATE = 2_000
OUTLINE = (
    "## Chapter 1: The Hive\nPurpose: How a colony works.\nBeats:\n- The queen\n\n"
    "## Chapter 2: The Site\nPurpose: Where to put it.\nBeats:\n- Sun\n"
)
CHAPTER_ONE = "# Chapter 1: The Hive\n\nBees live in colonies of tens of thousands."
CHAPTER_TWO = "# Chapter 2: The Site\n\nPut the hive where the morning sun reaches it."


class Tone(NarratorInterface):
    """A steady tone that takes 0.4 seconds a word, so the pace is natural; optionally broken."""

    def __init__(self, broken: str = "") -> None:
        self.broken = broken
        self.calls = 0

    def narrate(self, text: str) -> Narration:
        self.calls += 1
        if self.broken and self.broken in text:
            raise ApplicationError(
                code="ENGINE_DOWN", message="the engine stopped", http_status=503
            )
        count = int(len(text.split()) * 0.4 * RATE)
        samples = [0.2 * math.sin(2 * math.pi * 220 * i / RATE) for i in range(count)]
        return Narration(RATE, array("f", samples))


def world(
    narrator: NarratorInterface | None,
) -> tuple[NarrationStageExecutor, InMemoryArtifactStore]:
    store = InMemoryArtifactStore()
    for name, text in {
        "outline.md": OUTLINE,
        "manuscript/src/chapter_01.md": CHAPTER_ONE,
        "manuscript/src/chapter_02.md": CHAPTER_TWO,
    }.items():
        store.put("run-1", name, text.encode("utf-8"))
    return NarrationStageExecutor(
        store, OutlineParser(), narrator, NarrationText(), NarrationGate()
    ), store


def run(executor: NarrationStageExecutor, attempt: int = 1):  # type: ignore[no-untyped-def]
    brief = BookBrief(BookKind.NONFICTION, "bees", 5_000_000)
    book_run = BookRun(
        "run-1", brief, NonfictionRecipes().plan(), Budget(cap=5_000_000), stage="narration"
    )
    return asyncio.run(executor.execute(book_run, attempt))


def manifest(store: InMemoryArtifactStore) -> dict[str, object]:
    data = store.get("run-1", "narration.json")
    assert data is not None
    return json.loads(data.decode("utf-8"))


def test_with_no_narrator_the_book_is_recorded_as_not_narrated_and_nothing_else_is_made() -> None:
    executor, store = world(None)
    report = run(executor)
    assert report.issues == () and manifest(store) == {"status": "not_narrated"}
    assert store.get("run-1", "narration/chapter_01.wav") is None


def test_each_chapter_is_narrated_to_a_wav_and_the_manifest_carries_the_ai_disclosure() -> None:
    executor, store = world(Tone())
    report = run(executor)
    assert report.issues == ()
    data = store.get("run-1", "narration/chapter_01.wav")
    assert data is not None
    with wave.open(io.BytesIO(data), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, RATE)
        assert wav.getnframes() > 0
    body = manifest(store)
    assert body["status"] == "narrated" and body["ai_narration"] is True
    assert "text-to-speech model" in str(body["disclosure"])
    assert [c["status"] for c in body["chapters"]] == ["narrated", "narrated"]  # type: ignore[index, union-attr]


def test_a_chapter_the_gate_refuses_is_not_kept_and_is_reported_without_stopping_the_run() -> None:
    class Silent(NarratorInterface):
        def narrate(self, text: str) -> Narration:
            return Narration(RATE, array("f", [0.0] * (RATE * 10)))

    executor, store = world(Silent())
    report = run(executor)
    assert store.get("run-1", "narration/chapter_01.wav") is None
    assert [issue.code for issue in report.issues] == ["NARRATION_REJECTED", "NARRATION_REJECTED"]
    assert "seconds of silence" in report.issues[0].detail
    assert not report.issues[0].blocking


def test_an_engine_that_fails_for_a_chapter_is_reported_and_the_others_are_still_narrated() -> None:
    executor, store = world(Tone(broken="colonies"))
    report = run(executor)
    assert [issue.code for issue in report.issues] == ["NARRATION_FAILED"]
    assert store.get("run-1", "narration/chapter_01.wav") is None
    assert store.get("run-1", "narration/chapter_02.wav") is not None


def test_a_redelivered_stage_narrates_only_the_chapters_that_are_not_done() -> None:
    narrator = Tone()
    executor, _store = world(narrator)
    run(executor)
    calls = narrator.calls
    run(executor, attempt=2)
    assert narrator.calls == calls


def test_a_chapter_missing_from_the_manuscript_is_a_missing_input() -> None:
    store = InMemoryArtifactStore()
    store.put("run-1", "outline.md", OUTLINE.encode("utf-8"))
    executor = NarrationStageExecutor(
        store, OutlineParser(), Tone(), NarrationText(), NarrationGate()
    )
    try:
        run(executor)
    except ApplicationError as error:
        assert error.code == "STAGE_INPUT_MISSING"
    else:
        raise AssertionError("a missing chapter must be refused")


def test_a_wav_that_already_exists_is_not_written_again_and_the_chapter_is_recorded() -> None:
    narrator = Tone()
    executor, store = world(narrator)
    store.put("run-1", "narration/chapter_01.wav", b"already there")
    run(executor)
    assert store.get("run-1", "narration/chapter_01.wav") == b"already there"
    assert manifest(store)["chapters"][0]["status"] == "narrated"  # type: ignore[index]


def test_a_narrator_that_changes_its_sample_rate_partway_is_a_failed_chapter() -> None:
    class Wobbling(NarratorInterface):
        def __init__(self) -> None:
            self.rate = RATE

        def narrate(self, text: str) -> Narration:
            self.rate = RATE * 2 if self.rate == RATE else RATE
            return Narration(self.rate, array("f", [0.1] * 10))

    executor, _store = world(Wobbling())
    report = run(executor)
    assert "NARRATION_FAILED" in [issue.code for issue in report.issues]
    assert "partway through a text" in report.issues[0].detail


def test_a_chapter_with_no_speakable_text_is_a_failed_chapter_not_a_crash() -> None:
    store = InMemoryArtifactStore()
    store.put("run-1", "outline.md", OUTLINE.encode("utf-8"))
    store.put("run-1", "manuscript/src/chapter_01.md", CHAPTER_ONE.encode("utf-8"))
    store.put("run-1", "manuscript/src/chapter_02.md", b"[^1]\n\n***")
    executor = NarrationStageExecutor(
        store, OutlineParser(), Tone(), NarrationText(), NarrationGate()
    )
    report = run(executor)
    assert [issue.code for issue in report.issues] == ["NARRATION_FAILED"]
    assert "no speakable words to narrate" in report.issues[0].detail


class Packager(AudiobookPackagerInterface):
    def __init__(self, record: dict[str, Any] | None = None) -> None:
        self.record = record or {"status": "packaged", "files": ["audiobook/x.mp3"], "failed": []}
        self.calls: list[tuple[Any, ...]] = []

    def problem(self) -> str | None:
        return None

    async def package(
        self,
        run: BookRun,
        title: str,
        author: str,
        parts: Sequence[AudiobookPart],
        sample: str | None,
        cover: str | None,
        complete: bool,
    ) -> dict[str, Any]:
        self.calls.append((title, author, list(parts), sample, cover, complete))
        return self.record


def with_packager(
    narrator: NarratorInterface | None,
    packager: AudiobookPackagerInterface | None,
    unavailable: str = "",
    listing: bool = False,
) -> tuple[NarrationStageExecutor, InMemoryArtifactStore]:
    _executor, store = world(narrator)
    if listing:
        store.put("run-1", "metadata.md", LISTING.encode("utf-8"))
    return (
        NarrationStageExecutor(
            store,
            OutlineParser(),
            narrator,
            NarrationText(),
            NarrationGate(),
            MetadataParser(DashRewriter()),
            "Adam",
            packager,
            unavailable,
        ),
        store,
    )


LISTING = (
    "Title: Hive Mind\nSubtitle: A calm guide\nDescription:\n"
    + " ".join(["Bees are easier to keep than most people think."] * 10)
    + "\nKeywords:\n"
    + "".join(f"- keyword {n}\n" for n in range(7))
    + "Categories:\n- Books > Science & Math\n"
)


def report_json(store: InMemoryArtifactStore) -> dict[str, Any]:
    data = store.get("run-1", "audiobook-report.json")
    assert data is not None
    loaded: dict[str, Any] = json.loads(data.decode("utf-8"))
    return loaded


def test_a_narrator_that_is_not_ready_is_one_non_blocking_issue_with_the_fix_and_a_report() -> None:
    executor, store = with_packager(None, None, "install it: uv sync --extra audiobook")
    report = run(executor)
    assert [issue.code for issue in report.issues] == ["AUDIOBOOK_NARRATOR_UNAVAILABLE"]
    assert not report.issues[0].blocking and "uv sync" in report.issues[0].detail
    assert manifest(store) == {
        "status": "not_narrated",
        "reason": "install it: uv sync --extra audiobook",
    }
    body = report_json(store)
    assert body["status"] == "not_narrated" and body["ai_narration"] is False
    assert "uv sync" in body["reason"]


def test_the_gap_is_not_flagged_twice_when_the_acx_stage_already_said_so() -> None:
    executor, store = with_packager(None, None, "install it")
    store.put("run-1", "acx-export.json", b"{}")
    assert run(executor).issues == ()


def test_a_switched_off_narration_has_a_report_and_no_issue() -> None:
    executor, store = with_packager(None, None)
    assert run(executor).issues == ()
    assert report_json(store)["reason"] == "audiobook narration is switched off"


def test_the_audio_the_acx_stage_made_is_reused_not_narrated_again() -> None:
    narrator = Tone()
    executor, store = with_packager(narrator, None)
    shared = bytes(wav_bytes(1.5))
    store.put("run-1", "acx/audio/chapter_01.wav", shared)
    store.put("run-1", "acx/audio/chapter_02.wav", shared)
    run(executor)
    assert narrator.calls == 0
    record = manifest(store)["chapters"][0]  # type: ignore[index]
    assert record["file"] == "acx/audio/chapter_01.wav" and record["seconds"] == 1.5


def wav_bytes(seconds: float) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(1_000)
        audio.writeframes(b"\x00\x00" * int(seconds * 1_000))
    return buffer.getvalue()


def test_the_narrated_book_is_handed_to_the_packager_in_reading_order() -> None:
    packager = Packager()
    executor, store = with_packager(Tone(), packager, listing=True)
    for name in ("opening-credits", "closing-credits", "retail-sample"):
        store.put("run-1", f"acx/audio/{name}.wav", wav_bytes(1))
    store.put("run-1", "acx/cover.jpg", b"jpg")
    assert run(executor).issues == ()
    title, author, parts, sample, cover, complete = packager.calls[0]
    assert (title, author, sample, cover, complete) == (
        "Hive Mind",
        "Adam",
        "acx/audio/retail-sample.wav",
        "acx/cover.jpg",
        True,
    )
    assert [(p.title, p.chapter) for p in parts] == [
        ("Opening Credits", False),
        ("Chapter 1: The Hive", True),
        ("Chapter 2: The Site", True),
        ("Closing Credits", False),
    ]
    body = report_json(store)
    assert body["status"] == "narrated" and body["packaging"] == "packaged"
    assert body["files"] == ["audiobook/x.mp3"] and body["narrated_chapters"] == 2
    assert manifest(store)["packaged"]["status"] == "packaged"  # type: ignore[index]


def test_with_no_listing_the_title_is_what_the_brief_names() -> None:
    packager = Packager()
    executor, _store = with_packager(Tone(), packager)
    run(executor)
    assert (
        packager.calls[0][0] == "bees"
        and packager.calls[0][3] is None
        and packager.calls[0][4] is None
    )


@pytest.mark.parametrize(
    ("record", "detail"),
    [
        ({"status": "skipped", "detail": "no ffmpeg", "files": [], "failed": []}, "no ffmpeg"),
        (
            {"status": "partial", "files": [], "failed": [{"file": "a.mp3", "detail": "bad"}]},
            "a.mp3: bad",
        ),
        ({"status": "failed", "files": [], "failed": []}, "nothing was packaged"),
    ],
)
def test_a_package_that_did_not_come_out_is_a_non_blocking_issue(
    record: dict[str, Any], detail: str
) -> None:
    executor, store = with_packager(Tone(), Packager(record))
    report = run(executor)
    assert [issue.code for issue in report.issues] == ["AUDIOBOOK_PACKAGE_FAILED"]
    assert detail in report.issues[0].detail and not report.issues[0].blocking
    assert report_json(store)["packaging"] == record["status"]


def test_a_chapter_that_is_not_narrated_leaves_the_book_partial_and_the_m4b_unmade() -> None:
    packager = Packager()
    executor, store = with_packager(Tone(broken="colonies"), packager)
    run(executor)
    assert packager.calls[0][5] is False
    assert [p.title for p in packager.calls[0][2]] == ["Chapter 2: The Site"]
    assert report_json(store)["status"] == "partial"


def test_the_report_carries_the_issues_the_audiobook_phase_recorded() -> None:
    executor, store = with_packager(None, None)
    brief = BookBrief(BookKind.NONFICTION, "bees", 5_000_000)
    book_run = BookRun(
        "run-1",
        brief,
        NonfictionRecipes().plan(),
        Budget(cap=5_000_000),
        stage="narration",
        issues=(
            QualityIssue("audiobook", "ACX_AUDIO_REJECTED", "chapter 1 too quiet", blocking=False),
            QualityIssue("build", "OTHER", "not mine", blocking=False),
        ),
    )
    asyncio.run(executor.execute(book_run, 1))
    assert [issue["code"] for issue in report_json(store)["issues"]] == ["ACX_AUDIO_REJECTED"]
