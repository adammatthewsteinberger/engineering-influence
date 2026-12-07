# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Starts a book run from a brief: saves it pending, then queues its first stage."""

import uuid
from collections.abc import Callable, Mapping
from contextlib import nullcontext
from datetime import date
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.queue_interface import QueueInterface
from engineering_influence.interfaces.run_repository_interface import RunRepositoryInterface
from engineering_influence.models.bible_card import BibleCard
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.source_entry import SourceEntry
from engineering_influence.models.stage_plan import StagePlan
from engineering_influence.services.acx_export_stage_executor import AcxExportStageExecutor
from engineering_influence.services.advance_run import AdvanceRun
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.audiobook_outline_stage_executor import (
    AudiobookOutlineStageExecutor,
)
from engineering_influence.services.interfaces.album_preflight_interface import (
    AlbumPreflightInterface,
)
from engineering_influence.services.interfaces.create_run_interface import CreateRunInterface
from engineering_influence.services.interfaces.spend_ceiling_interface import (
    SpendCeilingInterface,
)
from engineering_influence.services.lock_shooting_script_stage_executor import (
    LockShootingScriptStageExecutor,
)
from engineering_influence.services.nonfiction_recipes import NonfictionRecipes
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.screenplay_recipes import ScreenplayRecipes
from engineering_influence.services.screenplay_title_parser import ScreenplayTitleParser
from engineering_influence.services.shooting_revision_marks import ShootingRevisionMarks


class CreateRun(CreateRunInterface):
    """A brief becomes a run whose budget is the brief's cap, and whose stages are the plan for its kind.

    The run is saved before its first stage is queued, as ``ResumeRun`` does, so a worker that picks the stage up
    always finds the run. A crash between the two leaves a pending run that is never queued; it can be found in
    ``run runs`` and queued with ``run resume``, which is why nothing here is lost. The run id is a fresh UUID, so
    two briefs never share one. With a spend ceiling, a brief whose cap would break the operator's limits is refused
    before anything is saved or queued.
    """

    AUDIOBOOK_PLAN: ClassVar[StagePlan] = StagePlan(
        BookKind.NONFICTION,
        (AudiobookOutlineStageExecutor.STAGE, NonfictionRecipes.NARRATION_STAGE),
    )
    # The plan is stored with its kind, which picks the executors, so a novel's narration run has a plan of its own.
    AUDIOBOOK_PLANS: ClassVar[Mapping[BookKind, StagePlan]] = {
        BookKind.NONFICTION: AUDIOBOOK_PLAN,
        BookKind.NOVEL: StagePlan(
            BookKind.NOVEL,
            (AudiobookOutlineStageExecutor.STAGE, NovelRecipes.NARRATION_STAGE),
        ),
    }
    PLANS: ClassVar[Mapping[BookKind, StagePlan]] = {
        BookKind.NONFICTION: NonfictionRecipes().plan(),
        BookKind.NOVEL: NovelRecipes().plan(),
        BookKind.SCREENPLAY: ScreenplayRecipes().plan(),
        BookKind.ALBUM: AlbumRecipes().plan(),
    }

    def __init__(
        self,
        runs: RunRepositoryInterface,
        queue: QueueInterface,
        plans: Mapping[BookKind, StagePlan] | None = None,
        new_id: Callable[[], str] = lambda: uuid.uuid4().hex,
        ceiling: SpendCeilingInterface | None = None,
        artifacts: ArtifactStoreInterface | None = None,
        preflight: AlbumPreflightInterface | None = None,
        album_release: bool = False,
    ) -> None:
        """Remember the run repository, the queue, the plans per kind, the id source, the album pre-flight and whether
        this entry point can start an album's release stages (the band, the voice, the mix and the package): only the
        local runtime, which checks for their tools first, can."""
        self._runs = runs
        self._queue = queue
        self._plans = dict(self.PLANS if plans is None else plans)
        self._new_id = new_id
        self._ceiling = ceiling
        self._artifacts = artifacts
        self._preflight = preflight
        self._album_release = album_release

    def _store_sources(self, run_id: str, sources: tuple[SourceEntry, ...]) -> None:
        """Write each source as its artifact before the run is saved, so a run never starts without its sources."""
        if self._artifacts is None:
            return
        for entry in sources:
            self._artifacts.put(run_id, entry.artifact(), entry.text.encode("utf-8"))

    @staticmethod
    def _store_bible(
        artifacts: ArtifactStoreInterface, run_id: str, cards: tuple[BibleCard, ...]
    ) -> None:
        """Write each bible card as its artifact, so the run's scenes can draw on the cards they name."""
        for card in cards:
            artifacts.put(run_id, card.artifact(), card.encode().encode("utf-8"))

    @staticmethod
    def _article(kind: BookKind) -> str:
        """``a`` or ``an``, for a kind's name in a message."""
        return "an" if kind.value[0] in "aeiou" else "a"

    @staticmethod
    def _stop_at(plan: StagePlan, stage: str) -> StagePlan:
        """The plan up to and including the named stage, so the run completes there and runs nothing after it."""
        if stage not in plan.stages:
            raise ApplicationError(
                code="STOP_STAGE_UNKNOWN",
                message=f"{CreateRun._article(plan.kind)} {plan.kind.value} run has no stage {stage!r} to stop after",
                http_status=422,
            )
        return StagePlan(plan.kind, tuple(plan.stages[: plan.stages.index(stage) + 1]))

    @staticmethod
    def _without_audiobook(plan: StagePlan) -> StagePlan:
        """The plan without its audiobook phase (the ACX export and the narration), for a run that opted out."""
        phase = (
            AcxExportStageExecutor.STAGE,
            NonfictionRecipes.NARRATION_STAGE,
            NovelRecipes.NARRATION_STAGE,
        )
        return StagePlan(plan.kind, tuple(stage for stage in plan.stages if stage not in phase))

    def create(
        self,
        brief: BookBrief,
        sources: tuple[SourceEntry, ...] = (),
        previous_lock: str | None = None,
        stop_after: str | None = None,
        mode: str = "book",
        bible: tuple[BibleCard, ...] = (),
        title: str | None = None,
        previous_script: str | None = None,
        revision: int = 1,
        revision_date: str | None = None,
        servers: tuple[str, ...] | None = None,
        audiobook: bool = True,
        release: bool = True,
    ) -> BookRun:
        """Save a new pending run for the brief and queue its first stage; return the run. A previous shooting script
        lock, when given, is kept as the run's previous lock, so the run's scene numbers carry over from it."""
        if mode not in ("book", "audiobook"):
            raise ApplicationError(
                code="RUN_MODE_UNKNOWN",
                message=f"a book run is a book or an audiobook, not {mode!r}",
                http_status=422,
            )
        if mode == "audiobook" and brief.kind not in self.AUDIOBOOK_PLANS:
            raise ApplicationError(
                code="RUN_KIND_UNSUPPORTED",
                message="an audiobook run narrates a finished nonfiction manuscript or novel",
                http_status=422,
            )
        if not release and (brief.kind is not BookKind.ALBUM or mode == "audiobook"):
            raise ApplicationError(
                code="RUN_KIND_UNSUPPORTED",
                message="--no-release applies to an album: it stops the run after the sheet music",
                http_status=422,
            )
        plan = (
            self.AUDIOBOOK_PLANS[brief.kind] if mode == "audiobook" else self._plans.get(brief.kind)
        )
        if plan is not None and not release:
            plan = self._stop_at(plan, AlbumRecipes.ENGRAVE_STAGE)
        if plan is not None and mode == "book" and not audiobook:
            plan = self._without_audiobook(plan)
        if plan is not None and stop_after is not None:
            plan = self._stop_at(plan, stop_after)
        if plan is None:
            raise ApplicationError(
                code="RUN_KIND_UNSUPPORTED",
                message=f"this build cannot start {self._article(brief.kind)} {brief.kind.value} book",
                http_status=422,
            )
        if brief.kind is BookKind.ALBUM and release and not self._album_release:
            raise ApplicationError(
                code="RUN_KIND_UNSUPPORTED",
                message="an album's release stages (the band, the voice, the mix and the package) need the tools "
                "``ei book create`` checks for: only that command can start an album with a release, and any other "
                "entry point can start one only with no release, which stops after the sheet music",
                http_status=422,
            )
        if brief.kind is BookKind.ALBUM and sources:
            raise ApplicationError(
                code="RUN_KIND_UNSUPPORTED",
                message="an album run takes no source folder: the idea is the brief",
                http_status=422,
            )
        if brief.album is not None and self._preflight is not None:
            self._preflight.check(brief, release)
        if brief.kind is BookKind.SCREENPLAY and not sources:
            raise ApplicationError(
                code="SCREENPLAY_NO_SOURCES",
                message="a screenplay run needs a source folder, given with --source",
                http_status=422,
            )
        if bible and brief.kind is not BookKind.SCREENPLAY:
            raise ApplicationError(
                code="BIBLE_KIND_UNSUPPORTED",
                message="a bible is for screenplay runs only",
                http_status=422,
            )
        if previous_lock is not None and brief.kind is not BookKind.SCREENPLAY:
            raise ApplicationError(
                code="RUN_KIND_UNSUPPORTED",
                message="a shooting script lock is for screenplay runs only",
                http_status=422,
            )
        if title is not None and brief.kind is not BookKind.SCREENPLAY:
            raise ApplicationError(
                code="RUN_KIND_UNSUPPORTED",
                message="a title file is for screenplay runs only",
                http_status=422,
            )
        if previous_script is not None and brief.kind is not BookKind.SCREENPLAY:
            raise ApplicationError(
                code="RUN_KIND_UNSUPPORTED",
                message="a previous shooting script is for screenplay runs only",
                http_status=422,
            )
        if revision_date is not None:
            try:
                date.fromisoformat(revision_date)
            except ValueError as error:
                raise ApplicationError(
                    code="RUN_REVISION_DATE_INVALID",
                    message=f"a revision date is YYYY-MM-DD, not {revision_date!r}",
                    http_status=422,
                ) from error
        if not 1 <= revision < len(ShootingRevisionMarks.COLOURS):
            raise ApplicationError(
                code="RUN_REVISION_INVALID",
                message=f"a revision is numbered 1 to {len(ShootingRevisionMarks.COLOURS) - 1}, not {revision}",
                http_status=422,
            )
        if (
            sources
            or bible
            or title is not None
            or previous_lock is not None
            or previous_script is not None
        ) and self._artifacts is None:
            raise ApplicationError(
                code="SOURCES_NOT_STORED",
                message="this build cannot keep source files for a run",
                http_status=500,
            )
        with nullcontext() if self._ceiling is None else self._ceiling.hold():
            if self._ceiling is not None:
                self._ceiling.admit_new(brief.budget_micro_usd)
            run = BookRun(
                self._new_id(),
                brief,
                plan,
                Budget(cap=brief.budget_micro_usd),
                servers=servers,
            )
            self._store_sources(run.run_id, sources)
            if self._artifacts is not None:
                self._store_bible(self._artifacts, run.run_id, bible)
            if previous_script is not None and self._artifacts is not None:
                self._artifacts.put(
                    run.run_id, ShootingRevisionMarks.BASELINE, previous_script.encode("utf-8")
                )
                self._artifacts.put(
                    run.run_id, ShootingRevisionMarks.REVISION, str(revision).encode("utf-8")
                )
                if revision_date is not None:
                    self._artifacts.put(
                        run.run_id,
                        ShootingRevisionMarks.REVISION_DATE,
                        revision_date.encode("utf-8"),
                    )
            if title is not None and self._artifacts is not None:
                self._artifacts.put(
                    run.run_id, ScreenplayTitleParser.ARTIFACT, title.encode("utf-8")
                )
            if previous_lock is not None and self._artifacts is not None:
                self._artifacts.put(
                    run.run_id,
                    LockShootingScriptStageExecutor.PREVIOUS,
                    previous_lock.encode("utf-8"),
                )
            self._runs.save(run)
        self._queue.enqueue(
            AdvanceRun.KIND, {"run_id": run.run_id, "stage": run.stage, "attempt": 1}
        )
        return run
