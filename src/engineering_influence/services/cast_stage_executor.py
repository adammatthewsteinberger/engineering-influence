# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The cast stage: a voice for every song, chosen by code from the banks the licence checks allow."""

import asyncio
import json
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.interfaces.voice_bank_interface import VoiceBankInterface
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.music.casting_need import CastingNeed
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voice_request import VoiceRequest
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.model_json_interface import ModelJsonInterface
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)
from engineering_influence.services.interfaces.voice_caster_interface import VoiceCasterInterface


class CastStageExecutor(StageExecutorInterface):
    """Reads the tracklist and the concept, asks the caster for one voice per song, and writes ``cast.json``: the voice
    of each song and the credit lines the chosen banks require. No model is called and nothing is spent.

    The run is a release when its plan holds ``package``; the concept says whether the album is religious or political,
    and a religious genre profile is religious whatever the concept says. The brief's ``voice`` is a part (``tenor``), a
    style a bank has, or else a bank id (``lem_ds25``, or ``lem_ds25:civet``, which limits casting to that bank); anything
    else is refused with ``VOICEBANK_UNKNOWN`` rather than guessed at. It fills in what a song's own request leaves open."""

    STAGE: ClassVar[str] = AlbumRecipes.CAST_STAGE
    OUTPUT: ClassVar[str] = "cast.json"
    RELIGIOUS_GENRES: ClassVar[frozenset[str]] = frozenset({"worship_ccm", "hymn", "gospel"})

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        document: ModelJsonInterface,
        parser: TracklistParserInterface,
        bank: VoiceBankInterface,
        caster: VoiceCasterInterface,
    ) -> None:
        """Read the run's artifacts, cast from `bank` with `caster`."""
        self._artifacts = artifacts
        self._document = document
        self._parser = parser
        self._bank = bank
        self._caster = caster

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Cast every song and store the result, or raise to stop the run."""
        album = run.brief.album
        if album is None:
            raise ApplicationError(
                code="STAGE_KIND_UNSUPPORTED",
                message="the cast stage is for an album",
                http_status=422,
            )
        concept = self._document.load(await self._read(run, "concept.md"))
        tracklist = self._parser.parse(await self._read(run, "tracklist.md"))
        need = CastingNeed(
            release="package" in run.plan.stages,
            religious=concept.get("religious") is True or album.genre in self.RELIGIOUS_GENRES,
            political=concept.get("political") is True,
            explicit=album.explicit,
        )
        banks, part, style = await asyncio.to_thread(self._preference, album.voice)
        attestations = await asyncio.to_thread(self._bank.attestations)
        requests = tuple(
            VoiceRequest(song.request.part or part, song.request.style or style)
            for song in tracklist.songs
        )
        voices = await asyncio.to_thread(self._caster.cast, banks, attestations, need, requests)
        used = {voice.bank_id for voice in voices}
        credits = sorted({bank.credit for bank in banks if bank.id in used and bank.credit})
        document = {
            "voices": [
                {"song": song.number, "title": song.title, "voice": voice.id}
                for song, voice in zip(tracklist.songs, voices, strict=True)
            ],
            "credits": credits,
            "release": need.release,
        }
        await asyncio.to_thread(
            self._artifacts.put,
            run.run_id,
            self.OUTPUT,
            json.dumps(document, indent=2).encode("utf-8"),
        )
        return StageReport()

    def _preference(
        self, preference: str | None
    ) -> tuple[tuple[Voicebank, ...], VoicePart | None, str | None]:
        """The banks to cast from, and the part or style the brief's voice asks for."""
        banks = self._bank.banks()
        if preference is None:
            return banks, None, None
        if preference in {part.value for part in VoicePart}:
            return banks, VoicePart(preference), None
        if any(preference in bank.styles for bank in banks):
            return banks, None, preference
        bank_id, _, mode = preference.partition(":")
        named = tuple(b for b in banks if b.id == bank_id and (not mode or mode in b.modes))
        if not named:
            raise ApplicationError(
                code="VOICEBANK_UNKNOWN",
                message=f"the brief's voice {preference!r} is not a voice part, a bank's style or a "
                "voicebank (ei voices list shows them)",
                http_status=422,
            )
        return named, None, None

    async def _read(self, run: BookRun, name: str) -> str:
        data = await asyncio.to_thread(self._artifacts.get, run.run_id, name)
        if data is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {self.STAGE!r} needs {name}, which this run has not stored",
                http_status=409,
            )
        return data.decode("utf-8")
