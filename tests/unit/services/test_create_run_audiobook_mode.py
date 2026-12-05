# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).

"""An audiobook run has the outline and narration plan, for a nonfiction book or a novel; any other mode, or an audiobook of a screenplay, is refused."""

import hashlib

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.infrastructure.in_memory_queue import InMemoryQueue
from engineering_influence.infrastructure.in_memory_run_repository import InMemoryRunRepository
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.source_entry import SourceEntry
from engineering_influence.services.create_run import CreateRun

BOOK = BookBrief(BookKind.NONFICTION, "a book", 1_000_000)
SOURCE = SourceEntry(1, "one", hashlib.sha256(b"one").hexdigest())


def test_an_audiobook_run_plans_the_outline_then_the_narration() -> None:
    creator = CreateRun(InMemoryRunRepository(), InMemoryQueue(), artifacts=InMemoryArtifactStore())
    run = creator.create(BOOK, (SOURCE,), None, None, "audiobook")
    assert tuple(run.plan.stages) == ("audiobook_outline", "narration")


def test_an_audiobook_run_of_a_novel_keeps_the_novel_kind_so_the_novel_executors_serve_it() -> None:
    creator = CreateRun(InMemoryRunRepository(), InMemoryQueue(), artifacts=InMemoryArtifactStore())
    run = creator.create(
        BookBrief(BookKind.NOVEL, "a novel", 1_000_000), (SOURCE,), None, None, "audiobook"
    )
    assert run.plan.kind is BookKind.NOVEL
    assert tuple(run.plan.stages) == ("audiobook_outline", "narration")


def test_a_book_run_keeps_its_whole_plan() -> None:
    creator = CreateRun(InMemoryRunRepository(), InMemoryQueue(), artifacts=InMemoryArtifactStore())
    run = creator.create(BOOK)
    assert "audiobook_outline" not in run.plan.stages


def test_an_unknown_mode_is_refused_and_nothing_is_saved() -> None:
    runs = InMemoryRunRepository()
    with pytest.raises(ApplicationError) as refused:
        CreateRun(runs, InMemoryQueue()).create(BOOK, mode="podcast")
    assert refused.value.code == "RUN_MODE_UNKNOWN"
    assert list(runs.run_ids()) == []


def test_an_audiobook_of_a_screenplay_is_refused() -> None:
    runs = InMemoryRunRepository()
    with pytest.raises(ApplicationError) as refused:
        CreateRun(runs, InMemoryQueue(), artifacts=InMemoryArtifactStore()).create(
            BookBrief(BookKind.SCREENPLAY, "a film", 1_000_000), (SOURCE,), None, None, "audiobook"
        )
    assert refused.value.code == "RUN_KIND_UNSUPPORTED"
    assert list(runs.run_ids()) == []


def test_a_book_run_can_opt_out_of_the_audiobook_phase_and_keeps_every_other_stage() -> None:
    creator = CreateRun(InMemoryRunRepository(), InMemoryQueue(), artifacts=InMemoryArtifactStore())
    whole = creator.create(BOOK)
    without = creator.create(BOOK, audiobook=False)
    assert whole.plan.stages[-2:] == ("audiobook", "narration")
    assert tuple(without.plan.stages) == tuple(whole.plan.stages[:-2])
    novel = creator.create(BookBrief(BookKind.NOVEL, "a novel", 1_000_000), audiobook=False)
    assert "audiobook" not in novel.plan.stages and "narration" not in novel.plan.stages


def test_a_stop_after_the_audiobook_phase_is_unknown_when_the_run_opted_out() -> None:
    creator = CreateRun(InMemoryRunRepository(), InMemoryQueue(), artifacts=InMemoryArtifactStore())
    with pytest.raises(ApplicationError) as refused:
        creator.create(BOOK, stop_after="narration", audiobook=False)
    assert refused.value.code == "STOP_STAGE_UNKNOWN"


def test_an_audiobook_run_narrates_whatever_the_opt_out_says() -> None:
    creator = CreateRun(InMemoryRunRepository(), InMemoryQueue(), artifacts=InMemoryArtifactStore())
    run = creator.create(BOOK, (SOURCE,), None, None, "audiobook", audiobook=False)
    assert tuple(run.plan.stages) == ("audiobook_outline", "narration")
