# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The album's first three stages: the model stages with the real templates and checks, and the cast stage."""

import asyncio
import json
from collections.abc import Sequence

import pytest
from album_fixtures import GENRES, POP, concept, tracklist

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.infrastructure.in_memory_journal import InMemoryJournal
from engineering_influence.infrastructure.prompt_library.toml_prompt_library import (
    TomlPromptLibrary,
)
from engineering_influence.infrastructure.pronunciation.cmu_dict_pronunciations import (
    CmuDictPronunciations,
)
from engineering_influence.interfaces.genre_profile_library_interface import (
    GenreProfileLibraryInterface,
)
from engineering_influence.interfaces.voice_bank_interface import VoiceBankInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.model_answer import ModelAnswer
from engineering_influence.models.model_request import ModelRequest
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.attestation import Attestation
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.models.tool_lock import ToolLock
from engineering_influence.models.tool_loop_limits import ToolLoopLimits
from engineering_influence.services.album_concept_check import AlbumConceptCheck
from engineering_influence.services.album_output_checks import AlbumOutputChecks
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.cast_stage_executor import CastStageExecutor
from engineering_influence.services.interfaces.ask_model_interface import AskModelInterface
from engineering_influence.services.interfaces.spend_guard_interface import SpendGuardInterface
from engineering_influence.services.lock_tool_grants import LockToolGrants
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.model_stage_executor import ModelStageExecutor
from engineering_influence.services.no_stage_guidance import NoStageGuidance
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.run_tool_loop import RunToolLoop
from engineering_influence.services.spend_guard import SpendGuard
from engineering_influence.services.syllable_stress import SyllableStress
from engineering_influence.services.tool_registry import ToolRegistry
from engineering_influence.services.tool_runner import ToolRunner
from engineering_influence.services.tracklist_check import TracklistCheck
from engineering_influence.services.tracklist_parser import TracklistParser
from engineering_influence.services.voice_caster import VoiceCaster
from engineering_influence.services.voice_eligibility import VoiceEligibility

CAP = 5_000_000
DOCUMENT = ModelJson()
PARSER = TracklistParser(DOCUMENT)
CHECKS = AlbumOutputChecks(
    PARSER,
    AlbumConceptCheck(DOCUMENT),
    TracklistCheck(SyllableStress(CmuDictPronunciations())),
    GENRES,
)


class Answers(AskModelInterface):
    def __init__(self, *texts: str) -> None:
        self.texts = list(texts)
        self.requests: list[ModelRequest] = []

    def ask(
        self,
        guard: SpendGuardInterface,
        run_id: str,
        stage: str,
        attempt: int,
        request: ModelRequest,
    ) -> ModelAnswer:
        self.requests.append(request)
        return ModelAnswer(self.texts.pop(0), True, (), 0, 1, False)


def brief(**album: object) -> BookBrief:
    return BookBrief(
        BookKind.ALBUM,
        "a long drive",
        CAP,
        album=AlbumSpec("pop", songs=3, **album),  # type: ignore[arg-type]
    )


def run_at(stage: str, album: BookBrief | None = None, release: bool = True) -> BookRun:
    plan = AlbumRecipes().plan()
    if not release:
        plan = type(plan)(plan.kind, plan.stages[:7])
    return BookRun("run-1", album or brief(), plan, Budget(cap=CAP), stage=stage)


def model_stage(
    store: InMemoryArtifactStore,
    answers: Answers,
    genres: GenreProfileLibraryInterface | None = None,
) -> ModelStageExecutor:
    registry = ToolRegistry(())
    limits = ToolLoopLimits()
    return ModelStageExecutor(
        AlbumRecipes(),
        TomlPromptLibrary(),
        store,
        RunToolLoop(answers, ToolRunner(registry, InMemoryJournal(), limits), limits),
        registry,
        LockToolGrants(ToolLock()),
        NoStageGuidance(),
        CHECKS,
        lambda budget: SpendGuard(Budget(cap=CAP)),
        genres=genres,
    )


def test_the_concept_stage_asks_with_the_albums_settings_and_stores_the_answer() -> None:
    store, answers = InMemoryArtifactStore(), Answers(concept())
    asyncio.run(model_stage(store, answers).execute(run_at("concept", brief(voice="tenor")), 1))
    prompt = answers.requests[0].prompt
    assert "Genre: pop. Number of songs: 3." in prompt and "a long drive" in prompt
    assert '<untrusted name="voice">\ntenor\n</untrusted>' in prompt
    assert json.loads((store.get("run-1", "concept.md") or b"").decode())["title"] == "Long Drive"


def test_the_tracklist_stage_reads_the_concept_and_asks_for_the_song_count() -> None:
    store, answers = InMemoryArtifactStore(), Answers(tracklist(3))
    store.put("run-1", "concept.md", concept().encode())
    asyncio.run(model_stage(store, answers).execute(run_at("tracklist"), 1))
    assert "Write exactly 3 songs" in answers.requests[0].prompt
    assert "Long Drive" in answers.requests[0].prompt
    assert store.get("run-1", "tracklist.md") is not None


def test_a_tracklist_with_the_wrong_count_is_repaired_once_with_the_findings() -> None:
    store, answers = InMemoryArtifactStore(), Answers(tracklist(2), tracklist(3))
    store.put("run-1", "concept.md", concept().encode())
    asyncio.run(model_stage(store, answers).execute(run_at("tracklist"), 1))
    assert "the brief asks for 3 songs, not 2" in answers.requests[1].prompt


def test_a_tracklist_that_stays_wrong_stops_the_run_with_its_own_code() -> None:
    store, answers = InMemoryArtifactStore(), Answers(tracklist(2), tracklist(2))
    store.put("run-1", "concept.md", concept().encode())
    with pytest.raises(ApplicationError) as stopped:
        asyncio.run(model_stage(store, answers).execute(run_at("tracklist"), 1))
    assert stopped.value.code == "ALBUM_TRACKLIST_INVALID"
    assert store.get("run-1", "tracklist.md") is None


def test_a_concept_that_stays_wrong_stops_the_run_with_its_own_code() -> None:
    store, answers = InMemoryArtifactStore(), Answers("not json", "still not json")
    with pytest.raises(ApplicationError) as stopped:
        asyncio.run(model_stage(store, answers).execute(run_at("concept"), 1))
    assert stopped.value.code == "ALBUM_CONCEPT_INVALID"


def test_an_unknown_genre_is_not_repaired() -> None:
    store, answers = InMemoryArtifactStore(), Answers(tracklist(3))
    store.put("run-1", "concept.md", concept().encode())
    odd = BookBrief(BookKind.ALBUM, "x", CAP, album=AlbumSpec("polka", songs=3))
    with pytest.raises(ApplicationError) as stopped:
        asyncio.run(model_stage(store, answers).execute(run_at("tracklist", odd), 1))
    assert stopped.value.code == "GENRE_UNKNOWN"
    assert len(answers.requests) == 1


def test_the_tracklist_prompt_carries_the_genres_numbered_forms_and_limits() -> None:
    from engineering_influence.models.music.album_spec import AlbumSpec  # noqa: F401

    store, answers = InMemoryArtifactStore(), Answers(tracklist(3))
    store.put("run-1", "concept.md", concept().encode())
    stage = model_stage(store, answers, GENRES)
    asyncio.run(stage.execute(run_at("tracklist"), 1))
    prompt = answers.requests[0].prompt
    assert "form 0: " in prompt and "form 1: " in prompt
    assert f"tempo: {POP.tempo_min} to {POP.tempo_max} bpm" in prompt
    assert f"meters: {', '.join(POP.meters)}" in prompt


def test_the_concept_prompt_marks_the_language_untrusted() -> None:
    store, answers = InMemoryArtifactStore(), Answers(concept())
    asyncio.run(model_stage(store, answers).execute(run_at("concept"), 1))
    assert '<untrusted name="language">' in answers.requests[0].prompt


def test_the_checks_say_which_stages_are_repaired_and_other_stages_pass() -> None:
    assert CHECKS.repairable("concept") and CHECKS.repairable("tracklist")
    assert not CHECKS.repairable("cast")
    CHECKS.check("cast", "anything", None)
    CHECKS.check("concept", concept(), None)
    CHECKS.check("tracklist", tracklist(2), None)
    with pytest.raises(ApplicationError) as invalid:
        CHECKS.check("tracklist", "no json", None)
    assert invalid.value.code == "STAGE_OUTPUT_INVALID"


class Bank(VoiceBankInterface):
    def __init__(
        self, banks: Sequence[Voicebank], attestations: Sequence[Attestation] = ()
    ) -> None:
        self._banks, self._attestations = tuple(banks), tuple(attestations)

    def banks(self) -> tuple[Voicebank, ...]:
        return self._banks

    def attestations(self) -> tuple[Attestation, ...]:
        return self._attestations

    def attest(self, attestation: Attestation) -> None:
        raise AssertionError("casting never writes")


def reviewed(banks: Sequence[Voicebank]) -> Bank:
    return Bank(banks, [Attestation(b.id, "terms_review", "", "Ada", "2026-12-06") for b in banks])


def caster(bank: Bank) -> CastStageExecutor:
    store = InMemoryArtifactStore()
    store.put("run-1", "concept.md", concept().encode())
    store.put("run-1", "tracklist.md", tracklist(2).encode())
    return CastStageExecutor(store, DOCUMENT, PARSER, bank, VoiceCaster(VoiceEligibility()))


def cast_of(executor: CastStageExecutor, run: BookRun) -> dict[str, object]:
    asyncio.run(executor.execute(run, 1))
    stored = executor._artifacts.get("run-1", "cast.json")
    return json.loads((stored or b"").decode())  # type: ignore[no-any-return]


def test_every_song_gets_a_voice_and_the_credit_lines_are_kept(make_bank) -> None:  # type: ignore[no-untyped-def]
    cast = cast_of(caster(reviewed([make_bank()])), run_at("cast"))
    assert [v["voice"] for v in cast["voices"]] == ["lem_ds25:civet", "lem_ds25:civet"]  # type: ignore[attr-defined]
    assert cast["credits"] == ["Vocal: Lem"] and cast["release"] is True


def test_a_run_without_a_package_stage_is_not_a_release(make_bank) -> None:  # type: ignore[no-untyped-def]
    assert (
        cast_of(caster(reviewed([make_bank()])), run_at("cast", release=False))["release"] is False
    )


def test_the_brief_may_name_a_bank_a_part_or_a_style(make_bank) -> None:  # type: ignore[no-untyped-def]
    banks = [make_bank(id="a_bank"), make_bank(id="b_bank", styles=("bright",), credit="")]
    for preference, expected in (
        ("b_bank", "b_bank:civet"),
        ("bright", "b_bank:civet"),
        ("baritone", "a_bank:civet"),
    ):
        cast = cast_of(caster(reviewed(banks)), run_at("cast", brief(voice=preference)))
        assert cast["voices"][0]["voice"] == expected  # type: ignore[index]


def test_a_voice_that_is_no_part_style_or_bank_is_refused_not_guessed_at(make_bank) -> None:  # type: ignore[no-untyped-def]
    for preference in ("lem_ds52", "nosuchbank:civet", "lem_ds25:nomode", "warmish"):
        with pytest.raises(ApplicationError) as refused:
            cast_of(caster(reviewed([make_bank()])), run_at("cast", brief(voice=preference)))
        assert refused.value.code == "VOICEBANK_UNKNOWN"
    assert cast_of(caster(reviewed([make_bank()])), run_at("cast", brief(voice="lem_ds25:quoll")))[
        "credits"
    ]


def test_a_religious_genre_is_cast_as_religious(make_bank) -> None:  # type: ignore[no-untyped-def]
    hymn = BookBrief(BookKind.ALBUM, "x", CAP, album=AlbumSpec("hymn", songs=2))
    banned = make_bank(religious="banned")
    with pytest.raises(ApplicationError) as refused:
        cast_of(caster(Bank([banned])), run_at("cast", hymn))
    assert refused.value.code == "NO_ELIGIBLE_VOICE"


def test_the_concepts_flags_and_the_explicit_setting_reach_the_caster(make_bank) -> None:  # type: ignore[no-untyped-def]
    store = InMemoryArtifactStore()
    store.put("run-1", "concept.md", concept(political=True).encode())
    store.put("run-1", "tracklist.md", tracklist(2).encode())
    executor = CastStageExecutor(
        store,
        DOCUMENT,
        PARSER,
        Bank([make_bank(political="banned")]),
        VoiceCaster(VoiceEligibility()),
    )
    with pytest.raises(ApplicationError) as refused:
        asyncio.run(executor.execute(run_at("cast"), 1))
    assert refused.value.code == "NO_ELIGIBLE_VOICE"


def test_the_cast_stage_needs_the_tracklist_and_an_album(make_bank) -> None:  # type: ignore[no-untyped-def]
    executor = CastStageExecutor(
        InMemoryArtifactStore(),
        DOCUMENT,
        PARSER,
        Bank([make_bank()]),
        VoiceCaster(VoiceEligibility()),
    )
    novel = BookRun(
        "run-1",
        BookBrief(BookKind.NOVEL, "x", CAP),
        NovelRecipes().plan(),
        Budget(cap=CAP),
    )
    with pytest.raises(ApplicationError) as wrong_kind:
        asyncio.run(executor.execute(novel, 1))
    assert wrong_kind.value.code == "STAGE_KIND_UNSUPPORTED"
    with pytest.raises(ApplicationError) as missing:
        asyncio.run(executor.execute(run_at("cast"), 1))
    assert missing.value.code == "STAGE_INPUT_MISSING"
