# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).

"""AudiobookPackager: files grouped to the ACX limit, resumable, and an encoder that fails is recorded, not raised."""

import asyncio
import io
import wave
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.audio_encoder_interface import AudioEncoderInterface
from engineering_influence.models.audiobook_part import AudiobookPart
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.services.audiobook_packager import AudiobookPackager
from engineering_influence.services.nonfiction_recipes import NonfictionRecipes


def wav(seconds: float) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(1_000)
        audio.writeframes(b"\x00\x00" * int(seconds * 1_000))
    return buffer.getvalue()


class Encoder(AudioEncoderInterface):
    def __init__(self, problem: str | None = None, fail: str = "") -> None:
        self._problem, self.fail = problem, fail
        self.mp3s: list[tuple[int, dict[str, str], Path | None]] = []
        self.m4bs: list[tuple[list[tuple[str, float]], dict[str, str]]] = []

    def problem(self) -> str | None:
        return self._problem

    def mp3(
        self, sources: Sequence[Path], target: Path, tags: Mapping[str, str], cover: Path | None
    ) -> None:
        if self.fail and self.fail in target.name:
            raise ApplicationError(
                code="AUDIOBOOK_ENCODE_FAILED", message="no good", http_status=502
            )
        self.mp3s.append((len(sources), dict(tags), cover))
        target.write_bytes(b"mp3")

    def m4b(
        self,
        sources: Sequence[Path],
        chapters: Sequence[tuple[str, float]],
        target: Path,
        tags: Mapping[str, str],
        cover: Path | None,
    ) -> None:
        if self.fail and self.fail in target.name:
            raise ApplicationError(
                code="AUDIOBOOK_ENCODE_FAILED", message="no good", http_status=502
            )
        self.m4bs.append((list(chapters), dict(tags)))
        target.write_bytes(b"m4b")


def book(store: InMemoryArtifactStore, lengths: Sequence[float]) -> list[AudiobookPart]:
    parts = []
    for number, seconds in enumerate(lengths, start=1):
        name = f"narration/chapter_{number:02d}.wav"
        store.put("run-1", name, wav(seconds))
        parts.append(AudiobookPart(f"Chapter {number}: Water", name))
    return parts


def package(
    packager: AudiobookPackager,
    parts: list[AudiobookPart],
    sample: str | None = None,
    cover: str | None = None,
    complete: bool = True,
) -> dict:  # type: ignore[type-arg]
    run = BookRun(
        "run-1",
        BookBrief(BookKind.NONFICTION, "bees", 1),
        NonfictionRecipes().plan(),
        Budget(cap=1),
        stage="narration",
    )
    return asyncio.run(packager.package(run, "Hive Mind", "Adam", parts, sample, cover, complete))


def test_a_limit_outside_acx_is_refused() -> None:
    for bad in (-1.0, 121.0):
        with pytest.raises(ValueError, match="120"):
            AudiobookPackager(InMemoryArtifactStore(), Encoder(), bad)


def test_every_chapter_is_a_file_with_a_sample_and_a_chaptered_m4b() -> None:
    store, encoder = InMemoryArtifactStore(), Encoder()
    parts = book(store, [1.0, 2.0])
    store.put("run-1", "acx/audio/retail-sample.wav", wav(0.5))
    store.put("run-1", "acx/cover.jpg", b"jpg")
    record = package(
        AudiobookPackager(store, encoder), parts, "acx/audio/retail-sample.wav", "acx/cover.jpg"
    )
    assert record["status"] == "packaged" and record["failed"] == []
    assert record["files"] == [
        "audiobook/chapters/01-chapter-1-water.mp3",
        "audiobook/chapters/02-chapter-2-water.mp3",
        "audiobook/hive-mind.m4b",
        "audiobook/retail-sample.mp3",
    ]
    assert store.get("run-1", "audiobook/hive-mind.m4b") == b"m4b"
    assert encoder.m4bs[0][0] == [("Chapter 1: Water", 1.0), ("Chapter 2: Water", 2.0)]
    tags = encoder.mp3s[0][1]
    assert (
        tags["title"] == "Chapter 1: Water"
        and tags["album"] == "Hive Mind"
        and tags["track"] == "1/2"
    )
    assert encoder.mp3s[0][2] is not None


def test_short_chapters_are_grouped_up_to_the_limit_and_credits_stand_alone() -> None:
    store, encoder = InMemoryArtifactStore(), Encoder()
    parts = book(store, [30.0, 30.0, 30.0, 90.0])
    store.put("run-1", "acx/audio/opening-credits.wav", wav(1))
    parts.insert(
        0, AudiobookPart("Opening Credits", "acx/audio/opening-credits.wav", chapter=False)
    )
    record = package(AudiobookPackager(store, encoder, group_minutes=1.5), parts)
    assert record["files"] == [
        "audiobook/chapters/01-opening-credits.mp3",
        "audiobook/chapters/02-chapter-1-water-and-2-more.mp3",
        "audiobook/chapters/03-chapter-4-water.mp3",
        "audiobook/hive-mind.m4b",
    ]
    assert [count for count, _, _ in encoder.mp3s] == [1, 3, 1]
    assert encoder.mp3s[1][1]["title"] == "Chapter 1: Water through Chapter 3: Water"


def test_a_chapter_after_credits_starts_a_new_group() -> None:
    store, encoder = InMemoryArtifactStore(), Encoder()
    parts = book(store, [10.0, 10.0])
    parts.insert(1, AudiobookPart("Interlude", "narration/chapter_01.wav", chapter=False))
    record = package(AudiobookPackager(store, encoder, group_minutes=5), parts)
    assert [count for count, _, _ in encoder.mp3s] == [1, 1, 1]
    assert record["status"] == "packaged"


def test_a_second_pass_keeps_what_is_stored_and_makes_only_what_is_missing() -> None:
    store, encoder = InMemoryArtifactStore(), Encoder(fail="02")
    parts = book(store, [1.0, 1.0])
    first = package(AudiobookPackager(store, encoder), parts)
    assert first["status"] == "partial"
    assert first["failed"] == [
        {"file": "audiobook/chapters/02-chapter-2-water.mp3", "detail": "no good"}
    ]
    again = Encoder()
    second = package(AudiobookPackager(store, again), parts)
    assert second["status"] == "packaged" and len(again.mp3s) == 1 and len(again.m4bs) == 0


def test_when_nothing_can_be_made_the_record_says_failed() -> None:
    store = InMemoryArtifactStore()
    record = package(
        AudiobookPackager(store, Encoder(fail=".")), book(store, [1.0]), complete=False
    )
    assert record["status"] == "failed" and record["files"] == []


def test_an_incomplete_book_gets_no_m4b_and_says_why() -> None:
    store, encoder = InMemoryArtifactStore(), Encoder()
    record = package(AudiobookPackager(store, encoder), book(store, [1.0]), complete=False)
    assert record["status"] == "packaged" and not encoder.m4bs and "M4B" in record["detail"]


def test_no_encoder_or_no_audio_is_skipped_with_the_reason() -> None:
    store = InMemoryArtifactStore()
    no_tool = package(AudiobookPackager(store, Encoder("no ffmpeg")), book(store, [1.0]))
    assert no_tool["status"] == "skipped" and no_tool["detail"] == "no ffmpeg"
    nothing = package(AudiobookPackager(store, Encoder()), [])
    assert nothing["status"] == "skipped" and "no chapter" in nothing["detail"]
    assert AudiobookPackager(store, Encoder("no ffmpeg")).problem() == "no ffmpeg"


def test_audio_the_run_has_not_stored_is_a_missing_input() -> None:
    store = InMemoryArtifactStore()
    with pytest.raises(ApplicationError) as error:
        package(
            AudiobookPackager(store, Encoder()),
            [AudiobookPart("Chapter 1", "narration/chapter_01.wav")],
        )
    assert error.value.code == "STAGE_INPUT_MISSING"


def test_a_title_with_no_letters_still_names_a_file() -> None:
    store = InMemoryArtifactStore()
    store.put("run-1", "a.wav", wav(1))
    record = package(AudiobookPackager(store, Encoder()), [AudiobookPart("???", "a.wav")])
    assert "audiobook/chapters/01-audiobook.mp3" in record["files"]
