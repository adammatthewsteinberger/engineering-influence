# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Packs a run's narrated audio into retail MP3s, a retail sample and a chaptered M4B, resumably."""

import asyncio
import io
import re
import tempfile
import wave
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path
from typing import Any, ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.audio_encoder_interface import (
    AudioEncoderInterface,
)
from engineering_influence.models.audiobook_part import AudiobookPart
from engineering_influence.models.book_run import BookRun
from engineering_influence.services.interfaces.audiobook_packager_interface import (
    AudiobookPackagerInterface,
)


class AudiobookPackager(AudiobookPackagerInterface):
    """Writes ``audiobook/chapters/NN-title.mp3`` (one per chapter, or per group), ``audiobook/retail-sample.mp3`` and
    ``audiobook/<title>.m4b``.

    **Grouping.** With ``group_minutes`` of 0 every part is its own file. With a limit, consecutive chapters are packed
    into one file up to that many minutes, for a book of hundreds of very short chapters (ACX caps a file at 120
    minutes, so use 90 or less); credits always stay alone, and a chapter longer than the limit is its own file.

    **Resumable.** An output that is stored already is kept and not made again. The WAVs are read one at a time into a
    temporary folder, because the encoder needs files and a long book is gigabytes of audio.

    **It never raises for an encoder.** A file that cannot be made is recorded with the reason, the others are still
    made, and the record's status says ``packaged``, ``partial`` or ``failed``. With no encoder on the machine the
    record is ``skipped`` with the exact fix. The M4B is made only from a complete book (``complete``), so a gap is not
    mistaken for a chapter.
    """

    PREFIX: ClassVar[str] = "audiobook"
    SAMPLE: ClassVar[str] = "audiobook/retail-sample.mp3"

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        encoder: AudioEncoderInterface,
        group_minutes: float = 0.0,
    ) -> None:
        """Remember the artifacts, the encoder and the longest a grouped file may be."""
        if group_minutes < 0 or group_minutes > 120:
            raise ValueError(
                "a file is grouped to between 0 and 120 minutes; ACX takes no more than 120"
            )
        self._artifacts = artifacts
        self._encoder = encoder
        self._group_seconds = group_minutes * 60.0

    def problem(self) -> str | None:
        """Why the files cannot be made on this machine, or None."""
        return self._encoder.problem()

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
        """Make and store every file not stored already; return what came of it."""
        problem = self.problem()
        if problem is not None:
            return {"status": "skipped", "detail": problem, "files": [], "failed": []}
        if not parts:
            return {
                "status": "skipped",
                "detail": "no chapter was narrated",
                "files": [],
                "failed": [],
            }
        return await asyncio.to_thread(
            self._package, run.run_id, title, author, tuple(parts), sample, cover, complete
        )

    def _package(
        self,
        run_id: str,
        title: str,
        author: str,
        parts: tuple[AudiobookPart, ...],
        sample: str | None,
        cover: str | None,
        complete: bool,
    ) -> dict[str, Any]:
        tags = {"artist": author, "album_artist": author, "album": title, "genre": "Audiobook"}
        have = set(self._artifacts.names(run_id))
        files: list[str] = []
        failed: list[dict[str, str]] = []
        with tempfile.TemporaryDirectory(prefix="audiobook-") as folder:
            work = Path(folder)
            art = self._fetch(run_id, cover, work / "cover.jpg") if cover else None
            wavs = {
                part.artifact: self._fetch(run_id, part.artifact, work / f"{n:03d}.wav")
                for n, part in enumerate(parts)
            }
            seconds = {name: self._seconds(path) for name, path in wavs.items()}
            groups = self._groups(parts, seconds)
            stem = self._slug(title)

            for number, group in enumerate(groups, start=1):
                label = (
                    group[0].title
                    if len(group) == 1
                    else f"{group[0].title} through {group[-1].title}"
                )
                name = (
                    f"{self.PREFIX}/chapters/{number:02d}-{self._slug(group[0].title)}"
                    + ("" if len(group) == 1 else f"-and-{len(group) - 1}-more")
                    + ".mp3"
                )
                self._make(
                    run_id,
                    work,
                    have,
                    files,
                    failed,
                    name,
                    partial(
                        self._mp3,
                        [wavs[p.artifact] for p in group],
                        tags={**tags, "title": label, "track": f"{number}/{len(groups)}"},
                        cover=art,
                    ),
                )
            if sample:
                self._make(
                    run_id,
                    work,
                    have,
                    files,
                    failed,
                    self.SAMPLE,
                    lambda target: self._mp3(
                        [self._fetch(run_id, sample, work / "sample.wav")],
                        target,
                        {**tags, "title": f"{title} (Sample)"},
                        art,
                    ),
                )
            if complete:
                self._make(
                    run_id,
                    work,
                    have,
                    files,
                    failed,
                    f"{self.PREFIX}/{stem}.m4b",
                    lambda target: self._encoder.m4b(
                        [wavs[p.artifact] for p in parts],
                        [(p.title, seconds[p.artifact]) for p in parts],
                        target,
                        {**tags, "title": title},
                        art,
                    ),
                )
        status = "failed" if failed and not files else "partial" if failed else "packaged"
        record: dict[str, Any] = {"status": status, "files": sorted(files), "failed": failed}
        if not complete:
            record["detail"] = "the M4B was not made because not every chapter was narrated"
        return record

    def _make(
        self,
        run_id: str,
        work: Path,
        have: set[str],
        files: list[str],
        failed: list[dict[str, str]],
        name: str,
        build: Callable[[Path], None],
    ) -> None:
        """Make one output unless it is stored already, store it, and note it in ``files`` or ``failed``."""
        if name in have:
            files.append(name)
            return
        target = work / "out" / Path(name).name
        target.parent.mkdir(exist_ok=True)
        try:
            build(target)
        except ApplicationError as error:
            failed.append({"file": name, "detail": error.message})
            return
        self._artifacts.put(run_id, name, target.read_bytes())
        target.unlink()
        files.append(name)

    def _mp3(
        self, sources: list[Path], target: Path, tags: dict[str, str], cover: Path | None
    ) -> None:
        self._encoder.mp3(sources, target, tags, cover)

    def _fetch(self, run_id: str, name: str, target: Path) -> Path:
        data = self._artifacts.get(run_id, name)
        if data is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"packaging needs {name}, which this run has not stored",
                http_status=409,
            )
        target.write_bytes(data)
        return target

    @staticmethod
    def _seconds(path: Path) -> float:
        with wave.open(io.BytesIO(path.read_bytes()), "rb") as audio:
            return audio.getnframes() / audio.getframerate()

    def _groups(
        self, parts: Sequence[AudiobookPart], seconds: dict[str, float]
    ) -> list[list[AudiobookPart]]:
        """Consecutive chapters packed up to the limit; credits, and every part when there is no limit, stand alone."""
        groups: list[list[AudiobookPart]] = []
        current: list[AudiobookPart] = []
        total = 0.0
        for part in parts:
            length = seconds[part.artifact]
            packable = bool(self._group_seconds) and part.chapter
            if current and (not packable or total + length > self._group_seconds):
                groups.append(current)
                current, total = [], 0.0
            if not packable:
                groups.append([part])
                continue
            current.append(part)
            total += length
        if current:
            groups.append(current)
        return groups

    @staticmethod
    def _slug(text: str) -> str:
        return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "audiobook"
