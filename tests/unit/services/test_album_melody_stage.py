"""The melody stage: each song's tune is drafted, joined with its words and chords into a score, checked and kept."""

import asyncio
import json
from collections.abc import Callable

import pytest
from album_fixtures import GENRES, tracklist

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.interfaces.voice_bank_interface import VoiceBankInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.attestation import Attestation
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.services.album_melody_stage_executor import AlbumMelodyStageExecutor
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.harmony_parser import HarmonyParser
from engineering_influence.services.interfaces.album_melody_check_interface import (
    AlbumMelodyCheckInterface,
)
from engineering_influence.services.interfaces.model_song_melody_drafter_interface import (
    ModelSongMelodyDrafterInterface,
)
from engineering_influence.services.json_object_reader import JsonObjectReader
from engineering_influence.services.lyric_sheet_json import LyricSheetJson
from engineering_influence.services.lyric_sheet_parser import LyricSheetParser
from engineering_influence.services.melody_parser import MelodyParser
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.music_xml_writer import MusicXmlWriter
from engineering_influence.services.note_splitter import NoteSplitter
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.pitch_speller import PitchSpeller
from engineering_influence.services.score_assembler import ScoreAssembler
from engineering_influence.services.score_json import ScoreJson
from engineering_influence.services.section_label_reader import SectionLabelReader
from engineering_influence.services.syllable_stress import SyllableStress
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000
GUARDS: list[object] = []
HARMONY = json.dumps({"sections": [{"label": "verse", "bars": [["C"], ["G"]]}]})


def tune(count: int = 4, **first: object) -> str:
    notes = [{"pitch": "E4", "start": n, "beats": 1, "syllable": n} for n in range(count)]
    notes[0].update(first)
    return json.dumps({"notes": notes})


def words() -> str:
    line = LyricLine(tuple(LyricWord((w,)) for w in ("the", "rain", "falls", "down")))
    sheet = LyricSheet("Rain Falls", (LyricSection(SectionLabel.VERSE, (line,)),))
    return LyricSheetJson().dumps(sheet)


class Drafter(ModelSongMelodyDrafterInterface):
    """Answers from a script, in order, and records what it was asked."""

    def __init__(self, *answers: str | ApplicationError) -> None:
        self.answers = list(answers)
        self.asked: list[tuple[int, int, str]] = []
        self.guards: list[object] = []
        self.voices: list[VoiceProfile] = []

    def draft(  # type: ignore[no-untyped-def]
        self, run, guard, album, plan, sheet, harmony, voice, profile, try_number, findings=""
    ) -> str:
        self.guards.append(guard)
        self.voices.append(voice)
        self.asked.append((plan.number, try_number, findings))
        answer = self.answers.pop(0)
        if isinstance(answer, ApplicationError):
            raise answer
        return answer


class Check(AlbumMelodyCheckInterface):
    """Reports a scripted answer for each score it is shown, then none."""

    def __init__(self, *answers: tuple[str, ...]) -> None:
        self.answers = list(answers)
        self.seen: list[tuple[Score, VoiceProfile]] = []

    def problems(self, score: Score, voice: VoiceProfile) -> tuple[str, ...]:
        self.seen.append((score, voice))
        return self.answers.pop(0) if self.answers else ()

    def section_problems(
        self, score: Score, voice: VoiceProfile
    ) -> tuple[str, ...]:  # pragma: no cover - the stage checks whole songs
        return ()


class Bank(VoiceBankInterface):
    def __init__(self, *banks: Voicebank) -> None:
        self._banks = banks

    def banks(self) -> tuple[Voicebank, ...]:
        return self._banks

    def attestations(self) -> tuple[Attestation, ...]:
        raise AssertionError("melody never reads attestations")

    def attest(self, attestation: Attestation) -> None:
        raise AssertionError("melody never writes")


def executor(
    drafter: Drafter,
    check: Check,
    pronunciations: PronunciationsInterface,
    store: InMemoryArtifactStore,
    bank: Bank,
) -> AlbumMelodyStageExecutor:
    reader, labels = JsonObjectReader(), SectionLabelReader()
    return AlbumMelodyStageExecutor(
        store,
        TracklistParser(ModelJson()),
        drafter,
        LyricSheetParser(reader, labels),
        HarmonyParser(reader, labels),
        MelodyParser(reader),
        ScoreAssembler(SyllableStress(pronunciations)),
        check,
        ScoreJson(),
        MusicXmlWriter(NoteSplitter(), PitchSpeller()),
        GENRES,
        bank,
        lambda budget: GUARDS.append(budget) or budget,  # type: ignore[arg-type,return-value]
    )


def brief(genre: str = "pop", songs: int = 3) -> BookBrief:
    return BookBrief(BookKind.ALBUM, "a long drive", CAP, album=AlbumSpec(genre, songs=songs))


def run_for(album: BookBrief | None = None) -> BookRun:
    return BookRun(
        "run-1", album or brief(), AlbumRecipes().plan(), Budget(cap=CAP), stage="melody"
    )


def cast(songs: int, voice: str = "lem_ds25:civet") -> str:
    entries = [{"song": n, "title": f"Song {n}", "voice": voice} for n in range(1, songs + 1)]
    return json.dumps({"voices": entries, "credits": [], "release": False})


def stocked(songs: int = 3, voices: str | None = None) -> InMemoryArtifactStore:
    store = InMemoryArtifactStore()
    store.put("run-1", "tracklist.md", tracklist(songs, title="Rain Falls", form=1).encode())
    store.put("run-1", "cast.json", (voices or cast(songs)).encode())
    for number in range(1, songs + 1):
        store.put("run-1", f"lyrics/song_{number:02d}.json", words().encode())
        store.put("run-1", f"harmony/song_{number:02d}.json", HARMONY.encode())
    return store


def go(
    drafter: Drafter,
    store: InMemoryArtifactStore,
    pron: PronunciationsInterface,
    make_bank: Callable[..., Voicebank],
    run: BookRun | None = None,
    check: Check | None = None,
    bank: Bank | None = None,
) -> None:
    asyncio.run(
        executor(drafter, check or Check(), pron, store, bank or Bank(make_bank())).execute(
            run or run_for(), 1
        )
    )


def test_every_song_is_drafted_checked_and_stored_as_a_score_and_sheet_music(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    store, drafter = stocked(), Drafter(tune(), tune(), tune())
    go(drafter, store, real_pronunciations, make_bank)
    assert [a[:2] for a in drafter.asked] == [(1, 1), (2, 1), (3, 1)]
    for number in (1, 2, 3):
        saved = store.get("run-1", f"score/song_{number:02d}.json") or b""
        score = ScoreJson().loads(saved.decode())
        assert score.title == "Rain Falls" and len(score.notes) == 4
        assert (score.key.tonic, score.tempo.bpm) == ("C", 90)
        assert [s.text for s in score.syllables] == ["the", "rain", "falls", "down"]
        sheet = store.get("run-1", f"score/song_{number:02d}.musicxml") or b""
        assert sheet.startswith(b"<?xml") and b"<score-partwise" in sheet


def test_a_stored_song_is_never_drafted_again(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    store = stocked()
    store.put("run-1", "score/song_02.json", b"{}")
    drafter = Drafter(tune(), tune())
    go(drafter, store, real_pronunciations, make_bank)
    assert [a[0] for a in drafter.asked] == [1, 3]
    assert store.get("run-1", "score/song_02.json") == b"{}"
    assert "score/song_02.musicxml" not in store.names("run-1")


def test_the_check_and_the_drafter_get_the_range_of_the_voice_cast_for_the_song(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    rich = make_bank()
    high = make_bank(id="other_bank", range=_range(make_bank, "C4", "C6"))
    voices = [
        {"song": 1, "title": "a", "voice": "lem_ds25:civet"},
        {"song": 2, "title": "b", "voice": "other_bank:civet"},
    ]
    store = stocked(2, json.dumps({"voices": voices}))
    drafter, check = Drafter(tune(), tune()), Check()
    go(
        drafter,
        store,
        real_pronunciations,
        make_bank,
        run_for(brief(songs=2)),
        check,
        Bank(rich, high),
    )
    assert drafter.voices == [rich.range, high.range]
    assert [voice for _, voice in check.seen] == [rich.range, high.range]


def _range(make_bank: Callable[..., Voicebank], low: str, high: str) -> VoiceProfile:
    from engineering_influence.models.music.pitch import Pitch

    base = make_bank().range
    return VoiceProfile(
        base.part, Pitch.parse(low), Pitch.parse(high), Pitch.parse(low), Pitch.parse(high)
    )


def test_a_score_that_fails_a_check_is_redone_once_with_the_findings(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    store, drafter = stocked(1), Drafter(tune(), tune())
    check = Check(("a rest falls inside a word", "a note is too high"))
    go(drafter, store, real_pronunciations, make_bank, run_for(brief(songs=1)), check)
    assert [a[:2] for a in drafter.asked] == [(1, 1), (1, 2)]
    assert drafter.asked[0][2] == ""
    assert drafter.asked[1][2] == "a rest falls inside a word; a note is too high"
    assert "score/song_01.json" in store.names("run-1")


@pytest.mark.parametrize(
    ("first", "reason"),
    [
        ("no json here", "the melody cannot be read"),
        (tune(3), "the melody does not sing the lyrics"),
        (tune(beats=0.9), "cannot be written out"),
        (tune(pitch="H9"), "not a pitch name"),
    ],
)
def test_a_tune_that_cannot_be_read_sung_or_written_is_redone_with_the_reason(
    first: str,
    reason: str,
    real_pronunciations: PronunciationsInterface,
    make_bank: Callable[..., Voicebank],
) -> None:
    store, drafter = stocked(1), Drafter(first, tune())
    go(drafter, store, real_pronunciations, make_bank, run_for(brief(songs=1)))
    assert reason in drafter.asked[1][2]
    assert "score/song_01.json" in store.names("run-1")


def test_a_second_failed_draft_is_redone_a_third_time_with_its_own_findings(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    store, drafter = stocked(1), Drafter(tune(), tune(), tune())
    check = Check(("first problem",), ("second problem",))
    go(drafter, store, real_pronunciations, make_bank, run_for(brief(songs=1)), check)
    assert [a[:2] for a in drafter.asked] == [(1, 1), (1, 2), (1, 3)]
    assert drafter.asked[2][2] == "second problem"
    assert "score/song_01.json" in store.names("run-1")


def test_a_section_the_drafter_gave_up_on_is_redrafted_with_the_song_and_its_reason(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    gave_up = ApplicationError(
        code="ALBUM_MELODY_INVALID",
        message="song 1: the verse (sung section 1): a note is too low",
        http_status=422,
    )
    store, drafter = stocked(1), Drafter(gave_up, tune())
    go(drafter, store, real_pronunciations, make_bank, run_for(brief(songs=1)))
    assert [a[:2] for a in drafter.asked] == [(1, 1), (1, 2)]
    assert drafter.asked[1][2] == "song 1: the verse (sung section 1): a note is too low"
    assert "score/song_01.json" in store.names("run-1")


def test_any_other_error_from_the_drafter_stops_the_stage_at_once(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    unusable = ApplicationError(
        code="STAGE_ANSWER_UNUSABLE", message="the answer was cut off", http_status=502
    )
    store, drafter = stocked(1), Drafter(unusable, tune())
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, store, real_pronunciations, make_bank, run_for(brief(songs=1)))
    assert stopped.value is unusable and len(drafter.asked) == 1


def test_three_failed_drafts_stop_the_stage_and_name_the_song(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    store = stocked(2)
    drafter = Drafter(tune(), "nope", "nope", "nope")
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, store, real_pronunciations, make_bank, run_for(brief(songs=2)))
    assert stopped.value.code == "ALBUM_MELODY_INVALID" and stopped.value.http_status == 422
    assert stopped.value.message.startswith("song 2: ")
    assert "score/song_01.json" in store.names("run-1")
    assert "score/song_02.json" not in store.names("run-1")
    assert "score/song_02.musicxml" not in store.names("run-1")


def test_no_more_than_five_problems_are_quoted(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    many = tuple(f"problem {n}" for n in range(8))
    with pytest.raises(ApplicationError) as stopped:
        go(
            Drafter(tune(), tune(), tune()),
            stocked(1),
            real_pronunciations,
            make_bank,
            run_for(brief(songs=1)),
            Check(many, many, many),
        )
    assert stopped.value.message == "song 1: problem 0; problem 1; problem 2; problem 3; problem 4"


@pytest.mark.parametrize(
    "missing", ["tracklist.md", "cast.json", "lyrics/song_01.json", "harmony/song_01.json"]
)
def test_a_missing_input_stops_the_stage(
    missing: str,
    real_pronunciations: PronunciationsInterface,
    make_bank: Callable[..., Voicebank],
) -> None:
    full = stocked(1)
    fresh = InMemoryArtifactStore()
    for name in (n for n in full.names("run-1") if n != missing):
        fresh.put("run-1", name, full.get("run-1", name) or b"")
    drafter = Drafter()
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, fresh, real_pronunciations, make_bank, run_for(brief(songs=1)))
    assert stopped.value.code == "STAGE_INPUT_MISSING" and missing in stopped.value.message
    assert drafter.asked == []


@pytest.mark.parametrize(
    "text", ["not json", "[]", '{"voices": "x"}', '{"voices": [{"song": 1}]}', "{}"]
)
def test_a_cast_file_that_cannot_be_read_stops_the_stage(
    text: str,
    real_pronunciations: PronunciationsInterface,
    make_bank: Callable[..., Voicebank],
) -> None:
    store = stocked(1, text)
    drafter = Drafter()
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, store, real_pronunciations, make_bank, run_for(brief(songs=1)))
    assert stopped.value.code == "STAGE_INPUT_MISSING"
    assert "needs a cast.json it can read" in stopped.value.message and drafter.asked == []


def test_a_song_the_cast_stage_left_out_stops_the_stage(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    store = stocked(2, cast(1))
    drafter = Drafter(tune())
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, store, real_pronunciations, make_bank, run_for(brief(songs=2)))
    assert stopped.value.code == "STAGE_INPUT_MISSING"
    assert "a voice for song 2" in stopped.value.message


def test_a_voice_that_left_the_registry_stops_the_stage_naming_it(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    store = stocked(1, cast(1, "gone_bank:civet"))
    drafter = Drafter()
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, store, real_pronunciations, make_bank, run_for(brief(songs=1)))
    assert stopped.value.code == "VOICEBANK_UNKNOWN" and stopped.value.http_status == 422
    assert "gone_bank:civet" in stopped.value.message and drafter.asked == []


def test_an_unknown_genre_stops_the_stage_before_anything_is_asked(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    drafter = Drafter()
    with pytest.raises(ApplicationError) as stopped:
        go(drafter, stocked(), real_pronunciations, make_bank, run_for(brief("polka")))
    assert stopped.value.code == "GENRE_UNKNOWN" and drafter.asked == []


def test_another_kind_of_run_is_refused(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    novel = BookRun(
        "run-1", BookBrief(BookKind.NOVEL, "x", CAP), NovelRecipes().plan(), Budget(cap=CAP)
    )
    with pytest.raises(ApplicationError) as stopped:
        go(Drafter(), stocked(), real_pronunciations, make_bank, novel)
    assert stopped.value.code == "STAGE_KIND_UNSUPPORTED"


def test_one_spend_guard_serves_every_song_and_repair(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    GUARDS.clear()
    drafter = Drafter(tune(), tune(), tune(), tune())
    go(drafter, stocked(3), real_pronunciations, make_bank, check=Check((), ("x",)))
    assert len(GUARDS) == 1 and len(drafter.asked) == 4
    assert len({id(g) for g in drafter.guards}) == 1


def test_a_sheet_left_by_a_run_that_stopped_before_the_score_is_kept_not_rewritten(
    real_pronunciations: PronunciationsInterface, make_bank: Callable[..., Voicebank]
) -> None:
    store = stocked(1)
    store.put("run-1", "score/song_01.musicxml", b"<older sheet/>")
    go(Drafter(tune()), store, real_pronunciations, make_bank, run_for(brief(songs=1)))
    assert store.get("run-1", "score/song_01.musicxml") == b"<older sheet/>"
    assert "score/song_01.json" in store.names("run-1")
