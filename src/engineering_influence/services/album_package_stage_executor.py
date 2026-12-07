# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The package stage of an album: the files and papers a distributor takes, and a manifest of how they were made."""

import asyncio
import hashlib
import json
from functools import partial
from typing import Any, ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.album_tool_versions_interface import (
    AlbumToolVersionsInterface,
)
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.release_encoder_interface import ReleaseEncoderInterface
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.model_json_interface import ModelJsonInterface
from engineering_influence.services.interfaces.release_papers_interface import (
    ReleasePapersInterface,
)
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)


class AlbumPackageStageExecutor(StageExecutorInterface):
    """Each master becomes ``release/audio/song_NN.flac``, ``release/audio/song_NN_16bit.wav`` (dithered) and
    ``release/preview/song_NN.mp3``; a file already stored is not made again. Then ``release/metadata.json``,
    ``release/ai_disclosure.json`` and, last, ``release/manifest.json``, which marks the run done.

    **Nothing is uploaded, and no identifier is made up** (see ``ReleasePapers``). The manifest lists the SHA-256 of every
    master, release file and record of a check, the versions of the tools, and the checks' own records, so a release can
    be traced to what made it. A person still has to listen to it: the manifest says no one has.
    """

    STAGE: ClassVar[str] = AlbumRecipes.PACKAGE_STAGE
    MANIFEST: ClassVar[str] = "release/manifest.json"
    METADATA: ClassVar[str] = "release/metadata.json"
    DISCLOSURE: ClassVar[str] = "release/ai_disclosure.json"
    COVER: ClassVar[str] = "release/cover.jpg"
    HASHED: ClassVar[tuple[str, ...]] = ("masters/", "release/", "qc/")

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        tracklists: TracklistParserInterface,
        document: ModelJsonInterface,
        encoder: ReleaseEncoderInterface,
        versions: AlbumToolVersionsInterface,
        papers: ReleasePapersInterface,
        version: str,
    ) -> None:
        """Read the run's artifacts, encode with `encoder`, ask `versions` for the tools', write `papers`, and name `version` of this package."""
        self._artifacts = artifacts
        self._tracklists = tracklists
        self._document = document
        self._encoder = encoder
        self._versions = versions
        self._papers = papers
        self._version = version

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Package the album unless its manifest is stored, or raise to stop the run."""
        album = run.brief.album
        if album is None:
            raise ApplicationError(
                code="STAGE_KIND_UNSUPPORTED",
                message="the package stage is for an album",
                http_status=422,
            )
        stored = set(await asyncio.to_thread(self._artifacts.names, run.run_id))
        if self.MANIFEST in stored:
            return StageReport()
        songs = self._tracklists.parse(
            (await self._bytes(run, "tracklist.md")).decode("utf-8")
        ).songs
        concept = self._document.load((await self._bytes(run, "concept.md")).decode("utf-8"))
        cast = await self._load(run, "cast.json")
        await self._bytes(run, self.COVER)
        title = str(concept["title"])
        try:
            voices = {int(v["song"]): str(v["voice"]) for v in cast["voices"]}
            credits = [str(c) for c in cast["credits"]]
        except (KeyError, TypeError, ValueError) as error:
            raise self._unreadable(run, "cast.json", error) from error
        if missing := [p.number for p in songs if p.number not in voices]:
            raise self._unreadable(run, "cast.json", KeyError(f"no voice for song {missing[0]}"))
        records = await self._records(
            run
        )  # read now: a record that cannot be read must not be found after the encoding
        lengths: dict[int, float] = {}
        pending = [p.number for p in songs if not self._complete(stored, p.number)]
        if pending:
            await asyncio.to_thread(self._encoder.locate)
        for plan in songs:
            name = f"qc/master_{plan.number:02d}.json"
            qc = await self._load(run, name)
            try:
                lengths[plan.number] = float(qc["seconds"])
            except (KeyError, TypeError, ValueError) as error:
                raise self._unreadable(run, name, error) from error
            if plan.number in pending:
                master = await self._bytes(run, f"masters/song_{plan.number:02d}.wav")
                tags = {
                    "title": plan.title,
                    "album": title,
                    "track": f"{plan.number}/{len(songs)}",
                    "genre": album.genre,
                    "comment": "AI-generated lyrics, music and vocals",
                }
                await asyncio.to_thread(self._encode, run, plan.number, master, tags, stored)
        await self._store(
            run,
            self.METADATA,
            self._papers.metadata(
                title,
                album.genre,
                album.explicit,
                [(p.number, p.title, lengths[p.number], voices[p.number]) for p in songs],
            ),
            stored,
        )
        await self._store(
            run,
            self.DISCLOSURE,
            self._papers.disclosure(self._version, sorted(voices.items()), credits),
            stored,
        )
        manifest = self._papers.manifest(
            self._version,
            await asyncio.to_thread(self._versions.versions),
            await self._digests(run),
            records,
        )
        await self._store(run, self.MANIFEST, manifest, stored)
        return StageReport()

    @staticmethod
    def _complete(stored: set[str], number: int) -> bool:
        names = (
            f"release/audio/song_{number:02d}.flac",
            f"release/audio/song_{number:02d}_16bit.wav",
            f"release/preview/song_{number:02d}.mp3",
        )
        return all(name in stored for name in names)

    def _encode(
        self, run: BookRun, number: int, master: bytes, tags: dict[str, str], stored: set[str]
    ) -> None:
        """Encode the files of one song that are not stored yet, and store each as it is made."""
        files = (
            (f"release/audio/song_{number:02d}.flac", partial(self._encoder.flac, master, tags)),
            (f"release/audio/song_{number:02d}_16bit.wav", partial(self._encoder.wav16, master)),
            (
                f"release/preview/song_{number:02d}.mp3",
                partial(self._encoder.preview, master, tags),
            ),
        )
        for name, make in files:
            if name not in stored:
                try:
                    data = make()
                except ApplicationError as error:
                    if error.code != "STAGE_OUTPUT_INVALID":
                        raise
                    raise ApplicationError(
                        code="STAGE_OUTPUT_INVALID",
                        message=f"song {number}: {error.message}",
                        http_status=422,
                    ) from error
                self._artifacts.put(run.run_id, name, data)

    async def _digests(self, run: BookRun) -> dict[str, str]:
        """The SHA-256 of every master, release file and record of a check, except the manifest itself."""
        names = await asyncio.to_thread(self._artifacts.names, run.run_id)
        wanted = [n for n in names if n.startswith(self.HASHED) and n != self.MANIFEST]
        return {name: hashlib.sha256(await self._bytes(run, name)).hexdigest() for name in wanted}

    async def _records(self, run: BookRun) -> dict[str, Any]:
        """The checks' own records, by file name."""
        names = await asyncio.to_thread(self._artifacts.names, run.run_id)
        records: dict[str, Any] = {}
        for name in (n for n in names if n.startswith("qc/") and n.endswith(".json")):
            records[name] = await self._load(run, name)
        return records

    async def _load(self, run: BookRun, name: str) -> Any:
        """A stored JSON document, or STAGE_INPUT_MISSING when it is not stored or not JSON."""
        try:
            return json.loads(await self._bytes(run, name))
        except ValueError as error:
            raise self._unreadable(run, name, error) from error

    @staticmethod
    def _unreadable(run: BookRun, name: str, error: Exception) -> ApplicationError:
        return ApplicationError(
            code="STAGE_INPUT_MISSING",
            message=f"stage {run.stage!r} cannot read {name}: {error!r}",
            http_status=409,
        )

    async def _store(
        self, run: BookRun, name: str, document: dict[str, Any], stored: set[str]
    ) -> None:
        """Store the document as JSON unless it is stored."""
        if name not in stored:
            data = json.dumps(document, indent=2, sort_keys=True).encode("utf-8")
            await asyncio.to_thread(self._artifacts.put, run.run_id, name, data)

    async def _bytes(self, run: BookRun, name: str) -> bytes:
        data = await asyncio.to_thread(self._artifacts.get, run.run_id, name)
        if data is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} needs {name}, which this run has not stored",
                http_status=409,
            )
        return data
