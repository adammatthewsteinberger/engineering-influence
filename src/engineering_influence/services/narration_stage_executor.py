# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The optional non-Audible narration stage: each assembled chapter is read aloud by a narrator, gated, levelled and kept as WAV."""

import asyncio
import io
import json
import wave
from typing import Any, ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.narrator_interface import NarratorInterface
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.models.audiobook_part import AudiobookPart
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.outline import Outline
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.interfaces.audiobook_packager_interface import (
    AudiobookPackagerInterface,
)
from engineering_influence.services.interfaces.metadata_parser_interface import (
    MetadataParserInterface,
)
from engineering_influence.services.interfaces.narration_gate_interface import (
    NarrationGateInterface,
)
from engineering_influence.services.interfaces.narration_text_interface import (
    NarrationTextInterface,
)
from engineering_influence.services.interfaces.outline_parser_interface import (
    OutlineParserInterface,
)
from engineering_influence.services.narration_renderer import NarrationRenderer


class NarrationStageExecutor(StageExecutorInterface):
    """Narrates every chapter of the assembled manuscript, in order, and writes a manifest.

    **It is optional, and it can only help.** With no narrator the stage writes ``narration.json`` saying the book is not
    narrated and changes nothing else. With one, each chapter is read in segments (see ``NarrationText``), the segments
    joined with a short pause (see ``NarrationRenderer``), and the result is gated (see ``NarrationGate``). A chapter the
    gate refuses is not kept: it is recorded as ``AUDIO_REJECTED`` with the reasons, and a narrator that raises for a
    chapter records ``AUDIO_FAILED``. Neither stops the run, and neither puts audio in the book that the gate did not pass.

    A chapter is done when its record exists (``narrec_NN.json``), so a redelivered stage narrates only what is not
    done. The audio is 16-bit mono PCM WAV, ``narration/chapter_NN.wav``, levelled by the gate. Chapters are read from
    ``manuscript/src``, which ``assemble`` wrote.

    **A chapter the ``audiobook`` stage already narrated is not read twice.** Its ACX audio (``acx/audio/chapter_NN.wav``,
    already gated and levelled) is the chapter's audio, and the record names that file.

    **Then the audio is packaged** (see ``AudiobookPackager``): one retail MP3 per chapter, a retail sample and one
    chaptered M4B, in ``audiobook/``. Packaging is optional too: with no encoder on the machine it is reported
    (``AUDIOBOOK_PACKAGE_FAILED``) with the exact fix and the WAVs are kept.

    **A narrator that is not available is a report, not a failure.** ``unavailable`` is the reason, with the exact fix,
    that the runtime found; it becomes ``AUDIOBOOK_NARRATOR_UNAVAILABLE`` (non-blocking), unless the ``audiobook`` stage
    has said so already. ``audiobook-report.json`` is how the run came out, and the export merges it into
    ``quality-report.json``.
    """

    STAGE: ClassVar[str] = "narration"
    MANIFEST: ClassVar[str] = "narration.json"
    REPORT: ClassVar[str] = "audiobook-report.json"
    ACX_AUDIO: ClassVar[str] = "acx/audio"
    PHASE: ClassVar[tuple[str, ...]] = ("audiobook", "narration")
    DISCLOSURE: ClassVar[str] = (
        "This audiobook is narrated by a synthetic voice produced by a text-to-speech model, not by a human narrator."
    )

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        outlines: OutlineParserInterface,
        narrator: NarratorInterface | None,
        text: NarrationTextInterface,
        gate: NarrationGateInterface,
        metadata: MetadataParserInterface | None = None,
        author: str = "",
        packager: AudiobookPackagerInterface | None = None,
        unavailable: str = "",
    ) -> None:
        """Remember the artifacts, outlines, narrator, text, gate, metadata, author, packager and the reason there is no narrator."""
        self._artifacts = artifacts
        self._outlines = outlines
        self._narrator = narrator
        self._gate = gate
        self._renderer = NarrationRenderer(text)
        self._metadata = metadata
        self._author = author.strip()
        self._packager = packager
        self._unavailable = unavailable

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Narrate the chapters that are not done, package the audio, then write the manifest and the report."""
        narrator = self._narrator
        if narrator is None:
            return await self._not_narrated(run)
        outline = self._outlines.parse(await self._required(run, "outline.md"))
        headings = {chapter.number: chapter.heading() for chapter in outline.chapters}
        records = [await self._chapter(run, narrator, number) for number in self._numbers(outline)]
        issues = self._issues(records)
        packaged = await self._package(run, headings, records)
        if packaged is not None and packaged["status"] in ("skipped", "partial", "failed"):
            issues.append(self._package_issue(packaged))
        await self._store(
            run,
            self.MANIFEST,
            json.dumps(
                {
                    "status": "narrated",
                    "ai_narration": True,
                    "disclosure": self.DISCLOSURE,
                    "chapters": records,
                    **({} if packaged is None else {"packaged": packaged}),
                },
                indent=2,
            )
            + "\n",
        )
        narrated = sum(record["status"] == "narrated" for record in records)
        await self._report(
            run,
            {
                "status": "narrated" if narrated == len(records) else "partial",
                "narrated_chapters": narrated,
                "chapters": len(records),
                "files": [] if packaged is None else packaged["files"],
                "packaging": None if packaged is None else packaged["status"],
            },
            issues,
        )
        return StageReport(tuple(issues))

    async def _not_narrated(self, run: BookRun) -> StageReport:
        """No narrator: say why in the manifest and the report, and flag it once, with the fix, when it is a gap."""
        manifest: dict[str, Any] = {"status": "not_narrated"}
        issues: list[QualityIssue] = []
        if self._unavailable:
            manifest["reason"] = self._unavailable
            said = "acx-export.json" in await asyncio.to_thread(self._artifacts.names, run.run_id)
            if not said:
                issues.append(self._unavailable_issue(self._unavailable))
        await self._store(run, self.MANIFEST, json.dumps(manifest, indent=2) + "\n")
        await self._report(
            run,
            {
                "status": "not_narrated",
                "reason": self._unavailable or "audiobook narration is switched off",
            },
            issues,
        )
        return StageReport(tuple(issues))

    @classmethod
    def _unavailable_issue(cls, reason: str) -> QualityIssue:
        return QualityIssue(cls.STAGE, "AUDIOBOOK_NARRATOR_UNAVAILABLE", reason, blocking=False)

    @classmethod
    def _package_issue(cls, packaged: dict[str, Any]) -> QualityIssue:
        failures = "; ".join(f"{item['file']}: {item['detail']}" for item in packaged["failed"])
        detail = failures or str(packaged.get("detail", "nothing was packaged"))
        return QualityIssue(cls.STAGE, "AUDIOBOOK_PACKAGE_FAILED", detail, blocking=False)

    async def _report(self, run: BookRun, body: dict[str, Any], own: list[QualityIssue]) -> None:
        """Write how the audiobook phase came out: the issues the phase has recorded, and the ones this stage found."""
        seen = [issue for issue in run.issues if issue.stage in self.PHASE]
        document = {
            **body,
            "ai_narration": body["status"] != "not_narrated",
            "issues": [
                {"stage": issue.stage, "code": issue.code, "detail": issue.detail}
                for issue in [*seen, *own]
            ],
        }
        await self._store(
            run, self.REPORT, json.dumps(document, indent=2, ensure_ascii=False) + "\n"
        )

    async def _package(
        self, run: BookRun, headings: dict[int, str], records: list[dict[str, Any]]
    ) -> dict[str, Any] | None:
        """Hand the narrated audio, in reading order, to the packager; none when there is no packager."""
        if self._packager is None:
            return None
        names = set(await asyncio.to_thread(self._artifacts.names, run.run_id))
        parts = [
            AudiobookPart(
                headings[record["chapter"]],
                record.get("file", self._wav_name(record["chapter"])),
            )
            for record in records
            if record["status"] == "narrated"
        ]
        opening, closing = (
            f"{self.ACX_AUDIO}/{stem}.wav" for stem in ("opening-credits", "closing-credits")
        )
        sample = f"{self.ACX_AUDIO}/retail-sample.wav"
        if opening in names:
            parts.insert(0, AudiobookPart("Opening Credits", opening, chapter=False))
        if closing in names:
            parts.append(AudiobookPart("Closing Credits", closing, chapter=False))
        return await self._packager.package(
            run,
            await self._title(run),
            self._author,
            parts,
            sample if sample in names else None,
            "acx/cover.jpg" if "acx/cover.jpg" in names else None,
            all(record["status"] == "narrated" for record in records),
        )

    async def _title(self, run: BookRun) -> str:
        """The book's title from its listing, or what the brief names when the run has no listing."""
        listing = None if self._metadata is None else await self._read(run, "metadata.md")
        if listing is not None and self._metadata is not None:
            return self._metadata.parse(listing).title
        return run.brief.title_hint or run.brief.idea[:80]

    async def _chapter(
        self, run: BookRun, narrator: NarratorInterface, number: int
    ) -> dict[str, Any]:
        recorded = await self._read(run, self._record_name(number))
        if recorded is not None:
            loaded: dict[str, Any] = json.loads(recorded)
            return loaded
        record = await self._narrate(run, narrator, number)
        await self._store(
            run, self._record_name(number), json.dumps(record, ensure_ascii=False) + "\n"
        )
        return record

    async def _narrate(
        self, run: BookRun, narrator: NarratorInterface, number: int
    ) -> dict[str, Any]:
        source = await self._required(run, f"manuscript/src/chapter_{number:02d}.md")
        words = len(source.split())
        shared = f"{self.ACX_AUDIO}/chapter_{number:02d}.wav"
        if shared in await asyncio.to_thread(self._artifacts.names, run.run_id):
            data = await asyncio.to_thread(self._artifacts.get, run.run_id, shared)
            return self._record(
                number, "narrated", file=shared, seconds=self._seconds(data or b""), words=words
            )
        try:
            narration = self._renderer.render(narrator, source)
        except ApplicationError as error:
            return self._record(number, "failed", detail=error.message)
        problems = self._gate.problems(narration, words)
        if problems:
            return self._record(number, "rejected", detail="; ".join(problems))
        levelled = self._gate.normalise(narration)
        name = self._wav_name(number)
        if name not in await asyncio.to_thread(self._artifacts.names, run.run_id):
            await self._put(run, name, self._renderer.wav(levelled))
        return self._record(
            number, "narrated", file=name, seconds=round(levelled.seconds(), 1), words=words
        )

    @staticmethod
    def _seconds(wav: bytes) -> float:
        with wave.open(io.BytesIO(wav), "rb") as audio:
            return round(audio.getnframes() / audio.getframerate(), 1)

    @staticmethod
    def _record(number: int, status: str, **details: Any) -> dict[str, Any]:
        return {"chapter": number, "status": status, **details}

    def _issues(self, records: list[dict[str, Any]]) -> list[QualityIssue]:
        codes = {"rejected": "NARRATION_REJECTED", "failed": "NARRATION_FAILED"}
        issues: list[QualityIssue] = []
        for record in records:
            code = codes.get(record["status"])
            if code is not None:
                issues.append(
                    QualityIssue(
                        self.STAGE,
                        code,
                        f"chapter {record['chapter']}: {record['detail']}",
                        blocking=False,
                    )
                )
        return issues

    @staticmethod
    def _numbers(outline: Outline) -> list[int]:
        return [chapter.number for chapter in outline.chapters]

    @staticmethod
    def _record_name(number: int) -> str:
        return f"narrec_{number:02d}.json"

    @staticmethod
    def _wav_name(number: int) -> str:
        return f"narration/chapter_{number:02d}.wav"

    async def _required(self, run: BookRun, name: str) -> str:
        text = await self._read(run, name)
        if text is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} needs {name}, which this run has not stored",
                http_status=409,
            )
        return text

    async def _read(self, run: BookRun, name: str) -> str | None:
        data = await asyncio.to_thread(self._artifacts.get, run.run_id, name)
        return None if data is None else data.decode("utf-8")

    async def _store(self, run: BookRun, name: str, text: str) -> None:
        await self._put(run, name, text.encode("utf-8"))

    async def _put(self, run: BookRun, name: str, data: bytes) -> None:
        await asyncio.to_thread(self._artifacts.put, run.run_id, name, data)
