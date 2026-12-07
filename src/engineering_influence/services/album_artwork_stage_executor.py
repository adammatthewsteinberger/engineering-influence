# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The artwork stage of an album: a square cover that carries its title."""

import asyncio
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.album_cover_interface import AlbumCoverInterface
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.model_json_interface import ModelJsonInterface


class AlbumArtworkStageExecutor(StageExecutorInterface):
    """The title and the palette come from ``concept.md``; the seed is the run's id, so a run's cover is its own and the
    same run paints the same cover. ``release/cover.jpg`` is stored once and never painted again. Nothing is drafted
    and nothing is spent: the cover is painted by code, not by a model, and a better cover is a later change (the spec
    names the covers plugin API for it).
    """

    STAGE: ClassVar[str] = AlbumRecipes.ARTWORK_STAGE
    OUTPUT: ClassVar[str] = "release/cover.jpg"

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        document: ModelJsonInterface,
        cover: AlbumCoverInterface,
    ) -> None:
        """Read the run's artifacts and paint with `cover`."""
        self._artifacts = artifacts
        self._document = document
        self._cover = cover

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Paint the cover unless it is stored, or raise to stop the run."""
        if run.brief.album is None:
            raise ApplicationError(
                code="STAGE_KIND_UNSUPPORTED",
                message="the artwork stage is for an album",
                http_status=422,
            )
        stored = await asyncio.to_thread(self._artifacts.names, run.run_id)
        if self.OUTPUT in stored:
            return StageReport()
        text = await asyncio.to_thread(self._artifacts.get, run.run_id, "concept.md")
        if text is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} needs concept.md, which this run has not stored",
                http_status=409,
            )
        concept = self._document.load(text.decode("utf-8"))
        title = str(concept["title"])
        palette = tuple(str(word) for word in concept.get("palette", ()))
        image = await asyncio.to_thread(self._cover.paint, title, palette, run.run_id)
        await asyncio.to_thread(self._artifacts.put, run.run_id, self.OUTPUT, image)
        return StageReport()
