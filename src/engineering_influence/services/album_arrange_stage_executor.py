# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The arrange stage of an album: each stored score becomes a vocal guide and the band's parts, as MIDI."""

import asyncio
from hashlib import sha256
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.genre_profile_library_interface import (
    GenreProfileLibraryInterface,
)
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.music.score import Score
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.arranger_interface import ArrangerInterface
from engineering_influence.services.interfaces.midi_writer_interface import MidiWriterInterface
from engineering_influence.services.interfaces.score_json_interface import ScoreJsonInterface
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)


class AlbumArrangeStageExecutor(StageExecutorInterface):
    """Each song's stored score gets ``midi/song_NN_vocal.mid`` (the melody with its lyrics, for the singer), one
    ``midi/song_NN_band_<part>.mid`` for each part of the genre's band, and ``midi/song_NN_band.mid`` with every part.
    Nothing is drafted and nothing is spent: it reads only ``score/song_NN.json`` and the genre's profile.

    The seed is the first eight bytes of the sha256 of the run's id and the song's number, so a song is played the same way
    every time, two songs differently, and the seed is written into the band file. The band file is stored last, so it
    marks a song as done: a run that stopped before it keeps what it wrote and the song is arranged again, the same.
    Every score is read before any song is arranged, so a missing one stops the stage before it does anything.
    """

    STAGE: ClassVar[str] = AlbumRecipes.ARRANGE_STAGE

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        tracklists: TracklistParserInterface,
        scores: ScoreJsonInterface,
        genres: GenreProfileLibraryInterface,
        arranger: ArrangerInterface,
        writer: MidiWriterInterface,
    ) -> None:
        """Read the run's artifacts, take the genre from `genres`, play it with `arranger` and write the files with `writer`."""
        self._artifacts = artifacts
        self._tracklists = tracklists
        self._scores = scores
        self._genres = genres
        self._arranger = arranger
        self._writer = writer

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Arrange the songs whose band file is not stored yet, or raise to stop the run."""
        album = run.brief.album
        if album is None:
            raise ApplicationError(
                code="STAGE_KIND_UNSUPPORTED",
                message="the arrange stage is for an album",
                http_status=422,
            )
        songs = self._tracklists.parse(await self._read(run, "tracklist.md")).songs
        stored = set(await asyncio.to_thread(self._artifacts.names, run.run_id))
        pending: dict[int, Score] = {}
        for plan in songs:
            if f"midi/song_{plan.number:02d}_band.mid" not in stored:
                text = await self._read(run, f"score/song_{plan.number:02d}.json")
                pending[plan.number] = self._scores.loads(text)
        if not pending:
            return StageReport()
        profile = self._genres.get(album.genre)
        for number, score in pending.items():
            digest = sha256(f"{run.run_id}:{number}".encode()).digest()
            arrangement = self._arranger.arrange(score, profile, int.from_bytes(digest[:8], "big"))
            name = f"midi/song_{number:02d}"
            files = {f"{name}_vocal.mid": self._writer.write(score)}
            for part in arrangement.parts:
                files[f"{name}_band_{part}.mid"] = self._writer.write_band(
                    score, arrangement, (part,)
                )
            files[f"{name}_band.mid"] = self._writer.write_band(score, arrangement)
            for file, data in files.items():
                if file not in stored:
                    await self._put(run, file, data)
        return StageReport()

    async def _read(self, run: BookRun, name: str) -> str:
        data = await asyncio.to_thread(self._artifacts.get, run.run_id, name)
        if data is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} needs {name}, which this run has not stored",
                http_status=409,
            )
        return data.decode("utf-8")

    async def _put(self, run: BookRun, name: str, data: bytes) -> None:
        await asyncio.to_thread(self._artifacts.put, run.run_id, name, data)
