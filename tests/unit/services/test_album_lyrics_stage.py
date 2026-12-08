"""The lyrics stage: each song is drafted, checked and kept; one failed draft is redone; a stored song is never redone."""

import asyncio
import json

import pytest
from album_fixtures import GENRES, POP, concept, tracklist

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.services.album_lyrics_check import AlbumLyricsCheck
from engineering_influence.services.album_lyrics_stage_executor import AlbumLyricsStageExecutor
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.model_song_lyrics_drafter_interface import (
    ModelSongLyricsDrafterInterface,
)
from engineering_influence.services.json_object_reader import JsonObjectReader
from engineering_influence.services.lyric_checker import LyricChecker
from engineering_influence.services.lyric_sheet_json import LyricSheetJson
from engineering_influence.services.lyric_sheet_parser import LyricSheetParser
from engineering_influence.services.lyric_syllabifier import LyricSyllabifier
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.rhyme_classifier import RhymeClassifier
from engineering_influence.services.rhyme_key_finder import RhymeKeyFinder
from engineering_influence.services.rhyme_scheme_finder import RhymeSchemeFinder
from engineering_influence.services.section_label_reader import SectionLabelReader
from engineering_influence.services.syllable_stress import SyllableStress
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000
GUARDS: list[object] = []
VERSE = ["the sky is grey", "the clouds drift by", "I wait all day", "and watch the sky"]
CHORUS = ["rain falls down on me", "rain falls down on me", "set me free", "rain falls"]
FORM_ONE = ["verse", "chorus", "verse", "chorus", "bridge", "chorus"]


def words(title: str = "Rain Falls", labels: list[str] | None = None) -> str:
    return json.dumps(
        {
            "title": title,
            "sections": [
                {"label": label, "lines": CHORUS if label == "chorus" else VERSE}
                for label in labels or FORM_ONE
            ],
        }
    )


class Drafter(ModelSongLyricsDrafterInterface):
    """Answers from a script, in order, and records what it was asked."""

    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.asked: list[tuple[int, int, str]] = []
        self.guards: list[object] = []

    def draft(  # type: ignore[no-untyped-def]
        self,
        run,
        guard,
        album,
        plan: SongPlan,
        concept,
        tracklist,
        profile: GenreProfile,
        try_number,
        findings="",
    ) -> str:
        self.guards.append(guard)
        self.asked.append((plan.number, try_number, findings))
        return self.answers.pop(0)


def executor(
    drafter: Drafter, pronunciations: PronunciationsInterface, store: InMemoryArtifactStore
) -> AlbumLyricsStageExecutor:
    keys = RhymeKeyFinder(pronunciations)
    checker = LyricChecker(
        SyllableStress(pronunciations), RhymeSchemeFinder(keys, RhymeClassifier())
    )
    return AlbumLyricsStageExecutor(
        store,
        TracklistParser(ModelJson()),
        drafter,
        LyricSheetParser(JsonObjectReader(), SectionLabelReader()),
        LyricSyllabifier(SyllableStress(pronunciations)),
        AlbumLyricsCheck(checker),
        LyricSheetJson(),
        GENRES,
        lambda budget: GUARDS.append(budget) or budget,  # type: ignore[arg-type,return-value]
    )


def brief(genre: str = "pop", songs: int = 3) -> BookBrief:
    return BookBrief(BookKind.ALBUM, "a long drive", CAP, album=AlbumSpec(genre, songs=songs))


def run_for(album: BookBrief | None = None) -> BookRun:
    return BookRun(
        "run-1", album or brief(), AlbumRecipes().plan(), Budget(cap=CAP), stage="lyrics"
    )


def stocked(songs: int = 3, **changes: object) -> InMemoryArtifactStore:
    store = InMemoryArtifactStore()
    store.put("run-1", "concept.md", concept().encode())
    store.put(
        "run-1", "tracklist.md", tracklist(songs, title="Rain Falls", form=1, **changes).encode()
    )
    return store


def go(
    drafter: Drafter,
    store: InMemoryArtifactStore,
    pron: PronunciationsInterface,
    run: BookRun | None = None,
) -> None:
    asyncio.run(executor(drafter, pron, store).execute(run or run_for(), 1))


def test_every_song_is_drafted_checked_and_stored_as_canonical_json(
    real_pronunciations: PronunciationsInterface,
) -> None:
    store, drafter = stocked(), Drafter(words(), words(), words())
    go(drafter, store, real_pronunciations)
    assert [a[:2] for a in drafter.asked] == [(1, 1), (2, 1), (3, 1)]
    for name in ("lyrics/song_01.json", "lyrics/song_02.json", "lyrics/song_03.json"):
        saved = json.loads(store.get("run-1", name))  # type: ignore[arg-type]
        assert saved["title"] == "Rain Falls"
        assert [s["label"] for s in saved["sections"]] == FORM_ONE


def test_a_stored_song_is_never_drafted_again(real_pronunciations: PronunciationsInterface) -> None:
    store = stocked()
    store.put("run-1", "lyrics/song_02.json", b"{}")
    drafter = Drafter(words(), words())
    go(drafter, store, real_pronunciations)
    assert [a[0] for a in drafter.asked] == [1, 3]
    assert store.get("run-1", "lyrics/song_02.json") == b"{}"


def test_a_draft_that_fails_a_check_is_redone_once_with_the_findings(
    real_pronunciations: PronunciationsInterface,
) -> None:
    store, drafter = stocked(1), Drafter(words("Wrong Title"), words())
    go(drafter, store, real_pronunciations, run_for(brief(songs=1)))
    assert [a[:2] for a in drafter.asked] == [(1, 1), (1, 2)]
    assert drafter.asked[0][2] == "" and "Wrong Title" in drafter.asked[1][2]
    assert json.loads(store.get("run-1", "lyrics/song_01.json"))["title"] == "Rain Falls"  # type: ignore[arg-type]


def test_a_redraft_is_shown_the_words_it_is_fixing_but_the_stop_message_is_not(
    real_pronunciations: PronunciationsInterface,
) -> None:
    first = words("Wrong Title")
    store, drafter = stocked(1), Drafter(first, "no json", "still none")
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, store, real_pronunciations, run_for(brief(songs=1)))
    shown = drafter.asked[1][2]
    assert first in shown and shown.index(first) < shown.index("Wrong Title' but")
    assert "no json" in drafter.asked[2][2] and first not in drafter.asked[2][2]
    assert "still none" not in stopped.value.message and "cannot be read" in stopped.value.message


def test_words_that_cannot_be_read_are_redone_too(
    real_pronunciations: PronunciationsInterface,
) -> None:
    store, drafter = stocked(1), Drafter("no json here", words())
    go(drafter, store, real_pronunciations, run_for(brief(songs=1)))
    assert "cannot be read" in drafter.asked[1][2]


def test_a_second_failed_draft_is_redone_a_third_time_with_its_own_findings(
    real_pronunciations: PronunciationsInterface,
) -> None:
    store, drafter = stocked(1), Drafter(words("Wrong Title"), words("Other Title"), words())
    go(drafter, store, real_pronunciations, run_for(brief(songs=1)))
    assert [a[:2] for a in drafter.asked] == [(1, 1), (1, 2), (1, 3)]
    assert "Other Title" in drafter.asked[2][2] and "Wrong Title" not in drafter.asked[2][2]
    assert "lyrics/song_01.json" in store.names("run-1")


def test_three_failed_drafts_stop_the_stage_and_name_the_song(
    real_pronunciations: PronunciationsInterface,
) -> None:
    store = stocked(2)
    drafter = Drafter(words(), words("A"), words("B"), words("C"))
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, store, real_pronunciations, run_for(brief(songs=2)))
    assert stopped.value.code == "ALBUM_LYRICS_INVALID" and stopped.value.http_status == 422
    assert stopped.value.message.startswith("song 2: ")
    assert "lyrics/song_01.json" in store.names("run-1")
    assert "lyrics/song_02.json" not in store.names("run-1")


def test_no_more_than_five_problems_are_quoted(
    real_pronunciations: PronunciationsInterface,
) -> None:
    store = stocked(1)
    many = words("Other", ["verse"] * 7)
    drafter = Drafter(many, many, many)
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, store, real_pronunciations, run_for(brief(songs=1)))
    assert stopped.value.message.count("; ") <= 4


@pytest.mark.parametrize("missing", ["concept.md", "tracklist.md"])
def test_a_missing_input_stops_the_stage(
    missing: str, real_pronunciations: PronunciationsInterface
) -> None:
    full = stocked()
    fresh = InMemoryArtifactStore()
    for name in (n for n in full.names("run-1") if n != missing):
        fresh.put("run-1", name, full.get("run-1", name) or b"")
    drafter = Drafter()
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, fresh, real_pronunciations)
    assert stopped.value.code == "STAGE_INPUT_MISSING" and missing in stopped.value.message
    assert drafter.asked == []


def test_an_unknown_genre_stops_the_stage_before_anything_is_asked(
    real_pronunciations: PronunciationsInterface,
) -> None:
    drafter = Drafter()
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, stocked(), real_pronunciations, run_for(brief("polka")))
    assert stopped.value.code == "GENRE_UNKNOWN" and drafter.asked == []


def test_another_kind_of_run_is_refused(real_pronunciations: PronunciationsInterface) -> None:
    novel = BookRun(
        "run-1", BookBrief(BookKind.NOVEL, "x", CAP), NovelRecipes().plan(), Budget(cap=CAP)
    )
    with pytest.raises(ApplicationError) as stopped:
        go(Drafter(), stocked(), real_pronunciations, novel)
    assert stopped.value.code == "STAGE_KIND_UNSUPPORTED"


def test_the_drafter_gets_the_concept_the_tracklist_and_the_profile(
    real_pronunciations: PronunciationsInterface,
) -> None:
    seen: list[tuple[str, str, GenreProfile]] = []

    class Spy(Drafter):
        def draft(
            self, run, guard, album, plan, concept, tracklist, profile, try_number, findings=""
        ):  # type: ignore[no-untyped-def]
            seen.append((concept, tracklist, profile))
            return super().draft(
                run, guard, album, plan, concept, tracklist, profile, try_number, findings
            )

    go(Spy(words()), stocked(1), real_pronunciations, run_for(brief(songs=1)))
    assert json.loads(seen[0][0])["title"] == "Long Drive" and "Rain Falls" in seen[0][1]
    assert seen[0][2] is POP


def test_one_spend_guard_serves_every_song_and_repair(
    real_pronunciations: PronunciationsInterface,
) -> None:
    GUARDS.clear()
    drafter = Drafter(words(), words("Wrong"), words(), words())
    go(drafter, stocked(3), real_pronunciations)
    assert len(GUARDS) == 1 and len(drafter.asked) == 4
    assert len({id(g) for g in drafter.guards}) == 1


def test_the_stored_title_is_the_tracklists_even_when_case_differs(
    real_pronunciations: PronunciationsInterface,
) -> None:
    store = stocked(1)
    go(Drafter(words("rain  FALLS!")), store, real_pronunciations, run_for(brief(songs=1)))
    assert json.loads(store.get("run-1", "lyrics/song_01.json"))["title"] == "Rain Falls"  # type: ignore[arg-type]


def test_a_word_the_lyricist_left_whole_is_split_by_the_dictionary_and_stored_split(
    real_pronunciations: PronunciationsInterface,
) -> None:
    whole = words().replace("the clouds drift by", "the water drifts by")
    store, drafter = stocked(1), Drafter(whole)
    go(drafter, store, real_pronunciations, run_for(brief(songs=1)))
    assert [a[:2] for a in drafter.asked] == [(1, 1)]
    saved = json.loads(store.get("run-1", "lyrics/song_01.json"))  # type: ignore[arg-type]
    assert "the wa-ter drifts by" in saved["sections"][0]["lines"]
