"""The harmony stage: each song's chords are drafted, checked and kept; one failed draft is redone; a stored song is never redone."""

import asyncio
import json

import pytest
from album_fixtures import GENRES, concept, tracklist

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.services.album_harmony_check import AlbumHarmonyCheck
from engineering_influence.services.album_harmony_stage_executor import (
    AlbumHarmonyStageExecutor,
)
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.harmony_json import HarmonyJson
from engineering_influence.services.harmony_parser import HarmonyParser
from engineering_influence.services.interfaces.model_song_harmony_drafter_interface import (
    ModelSongHarmonyDrafterInterface,
)
from engineering_influence.services.json_object_reader import JsonObjectReader
from engineering_influence.services.lyric_sheet_json import LyricSheetJson
from engineering_influence.services.lyric_sheet_parser import LyricSheetParser
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.section_label_reader import SectionLabelReader
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000
GUARDS: list[object] = []
FORM = ["verse", "chorus", "verse", "chorus", "bridge", "chorus"]  # pop form 1
BARS = [12, 13, 12, 13, 12, 13]  # 75 bars of 4/4 at 90 bpm: the 200 seconds the plan asks for


def chords(bars: list[int] | None = None, labels: list[str] | None = None) -> str:
    names = ["C", "F", "G", "Am"]
    return json.dumps(
        {
            "sections": [
                {"label": label, "bars": [[names[b % 4]] for b in range(count)]}
                for label, count in zip(labels or FORM, bars or BARS, strict=True)
            ]
        }
    )


def sheet(syllables: int = 20) -> str:
    line = LyricLine((LyricWord(("la",) * syllables),))
    sections = tuple(LyricSection(SectionLabel(x), (line,)) for x in FORM)
    return LyricSheetJson().dumps(LyricSheet("Rain Falls", sections))


class Drafter(ModelSongHarmonyDrafterInterface):
    """Answers from a script, in order, and records what it was asked."""

    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.asked: list[tuple[int, int, str]] = []
        self.guards: list[object] = []
        self.sheets: list[LyricSheet] = []

    def draft(  # type: ignore[no-untyped-def]
        self, run, guard, album, plan, concept, sheet, profile, try_number, findings=""
    ) -> str:
        self.guards.append(guard)
        self.sheets.append(sheet)
        self.asked.append((plan.number, try_number, findings))
        return self.answers.pop(0)


def executor(drafter: Drafter, store: InMemoryArtifactStore) -> AlbumHarmonyStageExecutor:
    reader, labels = JsonObjectReader(), SectionLabelReader()
    return AlbumHarmonyStageExecutor(
        store,
        TracklistParser(ModelJson()),
        drafter,
        LyricSheetParser(reader, labels),
        HarmonyParser(reader, labels),
        AlbumHarmonyCheck(),
        HarmonyJson(),
        GENRES,
        lambda budget: GUARDS.append(budget) or budget,  # type: ignore[arg-type,return-value]
    )


def brief(genre: str = "pop", songs: int = 3) -> BookBrief:
    return BookBrief(BookKind.ALBUM, "a long drive", CAP, album=AlbumSpec(genre, songs=songs))


def run_for(album: BookBrief | None = None) -> BookRun:
    return BookRun(
        "run-1", album or brief(), AlbumRecipes().plan(), Budget(cap=CAP), stage="harmony"
    )


def stocked(songs: int = 3, syllables: int = 20) -> InMemoryArtifactStore:
    store = InMemoryArtifactStore()
    store.put("run-1", "concept.md", concept().encode())
    store.put("run-1", "tracklist.md", tracklist(songs, title="Rain Falls", form=1).encode())
    for number in range(1, songs + 1):
        store.put("run-1", f"lyrics/song_{number:02d}.json", sheet(syllables).encode())
    return store


def go(drafter: Drafter, store: InMemoryArtifactStore, run: BookRun | None = None) -> None:
    asyncio.run(executor(drafter, store).execute(run or run_for(), 1))


def test_every_song_is_drafted_checked_and_stored_as_canonical_json() -> None:
    store, drafter = stocked(), Drafter(chords(), chords(), chords())
    go(drafter, store)
    assert [a[:2] for a in drafter.asked] == [(1, 1), (2, 1), (3, 1)]
    for number in (1, 2, 3):
        saved = json.loads(store.get("run-1", f"harmony/song_{number:02d}.json"))  # type: ignore[arg-type]
        assert [s["label"] for s in saved["sections"]] == FORM
        assert [len(s["bars"]) for s in saved["sections"]] == BARS


def test_the_drafter_is_given_the_stored_words_of_the_song() -> None:
    drafter = Drafter(chords())
    go(drafter, stocked(1), run_for(brief(songs=1)))
    assert [s.label.value for s in drafter.sheets[0].sections] == FORM


def test_a_stored_song_is_never_drafted_again() -> None:
    store = stocked()
    store.put("run-1", "harmony/song_02.json", b"{}")
    drafter = Drafter(chords(), chords())
    go(drafter, store)
    assert [a[0] for a in drafter.asked] == [1, 3]
    assert store.get("run-1", "harmony/song_02.json") == b"{}"


def test_a_draft_that_fails_a_check_is_redone_once_with_the_findings() -> None:
    store = stocked(1)
    drafter = Drafter(chords(bars=[6] * 6), chords())
    go(drafter, store, run_for(brief(songs=1)))
    assert [a[:2] for a in drafter.asked] == [(1, 1), (1, 2)]
    assert drafter.asked[0][2] == "" and "which is about 75 bars" in drafter.asked[1][2]
    assert "harmony/song_01.json" in store.names("run-1")


def test_a_redraft_is_shown_the_chords_it_is_correcting() -> None:
    # Album run 18: song 6's redrafts, shown only "about 91 bars", went from 89 bars to 56 and then 71.
    store, first = stocked(1), chords(bars=[6] * 6)
    drafter = Drafter(first, chords())
    go(drafter, store, run_for(brief(songs=1)))
    shown = drafter.asked[1][2]
    assert shown.startswith(f"The previous chords:\n{first}\n\nWhy they failed: ")
    assert "which is about 75 bars" in shown.split("Why they failed: ", 1)[1]


def test_chords_that_cannot_be_read_are_redone_too() -> None:
    store, drafter = stocked(1), Drafter("no json here", chords())
    go(drafter, store, run_for(brief(songs=1)))
    assert "cannot be read" in drafter.asked[1][2]


def test_a_second_failed_draft_is_redone_a_third_time_with_its_own_findings() -> None:
    store = stocked(1)
    drafter = Drafter(chords(bars=[6] * 6), chords(bars=[7] * 6), chords())
    go(drafter, store, run_for(brief(songs=1)))
    assert [a[:2] for a in drafter.asked] == [(1, 1), (1, 2), (1, 3)]
    assert "is 42 bars" in drafter.asked[2][2] and "is 36 bars" not in drafter.asked[2][2]
    assert "harmony/song_01.json" in store.names("run-1")


def test_three_failed_drafts_stop_the_stage_and_name_the_song() -> None:
    store = stocked(2)
    drafter = Drafter(chords(), chords(bars=[6] * 6), chords(bars=[7] * 6), chords(bars=[5] * 6))
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, store, run_for(brief(songs=2)))
    assert stopped.value.code == "ALBUM_HARMONY_INVALID" and stopped.value.http_status == 422
    assert stopped.value.message.startswith("song 2: ")
    assert (
        "previous chords" not in stopped.value.message
    )  # the stop names the problems, not the chords
    assert "harmony/song_01.json" in store.names("run-1")
    assert "harmony/song_02.json" not in store.names("run-1")


def test_no_more_than_five_problems_are_quoted() -> None:
    store = stocked(1, syllables=100)
    cramped = chords(bars=[1] * 6)
    with pytest.raises(ApplicationError) as stopped:
        go(Drafter(cramped, cramped, cramped), store, run_for(brief(songs=1)))
    # the length problem comes first, so only four of the six section problems fit in the five shown
    assert stopped.value.message.count("give it more bars") == 4


@pytest.mark.parametrize("missing", ["concept.md", "tracklist.md", "lyrics/song_01.json"])
def test_a_missing_input_stops_the_stage(missing: str) -> None:
    full = stocked(1)
    fresh = InMemoryArtifactStore()
    for name in (n for n in full.names("run-1") if n != missing):
        fresh.put("run-1", name, full.get("run-1", name) or b"")
    drafter = Drafter()
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, fresh, run_for(brief(songs=1)))
    assert stopped.value.code == "STAGE_INPUT_MISSING" and missing in stopped.value.message
    assert drafter.asked == []


def test_an_unknown_genre_stops_the_stage_before_anything_is_asked() -> None:
    drafter = Drafter()
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, stocked(), run_for(brief("polka")))
    assert stopped.value.code == "GENRE_UNKNOWN" and drafter.asked == []


def test_another_kind_of_run_is_refused() -> None:
    novel = BookRun(
        "run-1", BookBrief(BookKind.NOVEL, "x", CAP), NovelRecipes().plan(), Budget(cap=CAP)
    )
    with pytest.raises(ApplicationError) as stopped:
        go(Drafter(), stocked(), novel)
    assert stopped.value.code == "STAGE_KIND_UNSUPPORTED"


def test_one_spend_guard_serves_every_song_and_repair() -> None:
    GUARDS.clear()
    drafter = Drafter(chords(), chords(bars=[6] * 6), chords(), chords())
    go(drafter, stocked(3))
    assert len(GUARDS) == 1 and len(drafter.asked) == 4
    assert len({id(g) for g in drafter.guards}) == 1
