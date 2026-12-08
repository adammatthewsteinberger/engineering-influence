"""The melody drafter: a song's tune is asked for one sung section at a time and joined into one song."""

import json
from dataclasses import replace

import pytest
from album_fixtures import POP, tracklist

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.prompt_library.toml_prompt_library import (
    TomlPromptLibrary,
)
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.chord_span import ChordSpan
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.form_section import FormSection
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.album_melody_check_interface import (
    AlbumMelodyCheckInterface,
)
from engineering_influence.services.interfaces.model_song_call_interface import (
    ModelSongCallInterface,
)
from engineering_influence.services.interfaces.score_assembler_interface import (
    ScoreAssemblerInterface,
)
from engineering_influence.services.interfaces.song_chart_interface import SongChartInterface
from engineering_influence.services.interfaces.syllable_rhythm_interface import (
    SyllableRhythmInterface,
)
from engineering_influence.services.json_object_reader import JsonObjectReader
from engineering_influence.services.melody_parser import MelodyParser
from engineering_influence.services.metric_grid import MetricGrid
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.model_song_melody_drafter import ModelSongMelodyDrafter
from engineering_influence.services.song_sections import SongSections
from engineering_influence.services.tracklist_parser import TracklistParser

CAP = 5_000_000
GUARD = object()
BAR = 1920
TENOR = VoiceProfile(
    VoicePart.TENOR, Pitch.parse("C3"), Pitch.parse("C5"), Pitch.parse("E3"), Pitch.parse("A4")
)
VERSE = LyricSection(
    SectionLabel.VERSE, (LyricLine((LyricWord(("wa", "ter")), LyricWord(("runs",)))),)
)
CHORUS = LyricSection(
    SectionLabel.CHORUS, (LyricLine((LyricWord(("rain",)), LyricWord(("falls",)))),)
)
SHEET = LyricSheet("Rain Falls", (VERSE, CHORUS, CHORUS))


def harmony(last_chorus: str = "F") -> Harmony:
    """intro, verse, chorus, chorus, outro: one 4/4 bar each."""
    labels = (
        SectionLabel.INTRO,
        SectionLabel.VERSE,
        SectionLabel.CHORUS,
        SectionLabel.CHORUS,
        SectionLabel.OUTRO,
    )
    chords = ("C", "Am", "F", last_chorus, "C")
    return Harmony(
        tuple(FormSection(label, 1) for label in labels),
        tuple(
            ChordSpan(ChordSymbol.parse(c), bar * BAR, Duration(BAR))
            for bar, c in enumerate(chords)
        ),
    )


def pitches(*names: str) -> str:
    return json.dumps({"pitches": list(names)})


VERSE_TUNE = pitches("E4", "F4", "G4")
CHORUS_TUNE = pitches("A4", "G4")


class Call(ModelSongCallInterface):
    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.asked: list[dict[str, object]] = []

    def ask(  # type: ignore[no-untyped-def]
        self, run, guard, number, values, try_number, findings="", part=""
    ) -> str:
        self.asked.append(
            {
                "number": number,
                "values": values,
                "try": try_number,
                "findings": findings,
                "part": part,
            }
        )
        return self.answers.pop(0)


class Chart(SongChartInterface):
    def lyrics(self, sheet: LyricSheet) -> str:
        return "LYRICS " + ", ".join(section.label.value for section in sheet.sections)

    def outline(
        self, sheet: LyricSheet
    ) -> str:  # pragma: no cover - the melody drafter never asks for it
        return "OUTLINE"

    def harmony(self, harmony: Harmony, time) -> str:  # type: ignore[no-untyped-def]
        form = harmony.form[0]
        return f"HARMONY {form.label.value} {form.bars} {time.numerator}/{time.denominator}"


class Assembler(ScoreAssemblerInterface):
    """Records each section it is asked to make a score of and hands back a stand-in score."""

    def __init__(self) -> None:
        self.made: list[tuple[object, ...]] = []

    def assemble(self, lyrics, harmony, notes, key, time, tempo) -> Score:  # type: ignore[no-untyped-def]
        self.made.append((lyrics, harmony, notes, key, time, tempo))
        return f"score {len(self.made)}"  # type: ignore[return-value]

    def syllables(self, lyrics: LyricSheet) -> tuple[Syllable, ...]:
        """Each word's first part stressed, the rest not."""
        return tuple(
            Syllable(part, 1 if index == 0 else 0, starts_word=index == 0)
            for section in lyrics.sections
            for line in section.lines
            for word in line.words
            for index, part in enumerate(word.parts)
        )


class Rhythm(SyllableRhythmInterface):
    """Puts syllable i at beat i, one beat long, and records what it was asked to set."""

    def __init__(self) -> None:
        self.asked: list[tuple[tuple[Syllable, ...], object, int]] = []

    def set(self, syllables, time, ticks) -> tuple[tuple[int, int], ...]:  # type: ignore[no-untyped-def]
        self.asked.append((syllables, time, ticks))
        return tuple((index * 480, 480) for index in range(len(syllables)))


class Check(AlbumMelodyCheckInterface):
    """Reports the scripted problems for each section score in turn, then none."""

    def __init__(self, *found: tuple[str, ...]) -> None:
        self.found = list(found)
        self.checked: list[tuple[object, VoiceProfile]] = []

    def problems(self, score: Score, voice: VoiceProfile) -> tuple[str, ...]:  # pragma: no cover
        return ()

    def section_problems(self, score: Score, voice: VoiceProfile) -> tuple[str, ...]:
        self.checked.append((score, voice))
        return self.found.pop(0) if self.found else ()


def drafter(  # type: ignore[no-untyped-def]
    call: Call,
    assembler: Assembler | None = None,
    check: Check | None = None,
    rhythm: Rhythm | None = None,
):
    return ModelSongMelodyDrafter(
        call,
        Chart(),
        MetricGrid(),
        SongSections(),
        MelodyParser(JsonObjectReader()),
        assembler or Assembler(),
        check or Check(),
        rhythm or Rhythm(),
    )


def song(**changes: object):  # type: ignore[no-untyped-def]
    return TracklistParser(ModelJson()).parse(tracklist(1, form=1, **changes)).songs[0]


def draft(
    call: Call,
    tune: Harmony | None = None,
    try_number: int = 1,
    findings: str = "",
    assembler: Assembler | None = None,
    check: Check | None = None,
    rhythm: Rhythm | None = None,
    **changes: object,
) -> str:
    album = AlbumSpec("pop", songs=3)
    brief = BookBrief(BookKind.ALBUM, "a long drive", CAP, album=album)
    book = BookRun("run-1", brief, AlbumRecipes().plan(), Budget(cap=CAP), stage="melody")
    profile = replace(POP, **changes) if changes else POP
    return drafter(call, assembler, check, rhythm).draft(
        book, GUARD, album, song(), SHEET, tune or harmony(), TENOR, profile, try_number, findings
    )  # type: ignore[arg-type]


def values(call: Call, index: int) -> dict[str, str]:
    return call.asked[index]["values"]  # type: ignore[return-value]


def test_each_sung_section_is_asked_for_on_its_own_with_its_chart_and_the_figures_of_the_checks() -> (
    None
):
    call = Call(VERSE_TUNE, CHORUS_TUNE)
    draft(call, try_number=2, findings="the chorus is too low")
    first = values(call, 0)
    assert (call.asked[0]["number"], call.asked[0]["try"], call.asked[0]["part"]) == (
        1,
        2,
        "section1.1",
    )
    assert call.asked[0]["findings"] == "the chorus is too low"
    assert (first["section"], first["position"], first["sections"]) == ("verse", "1", "3")
    assert first["lyrics"] == "LYRICS verse" and first["harmony"] == "HARMONY verse 1 4/4"
    assert (first["bars"], first["section_beats"], first["count"]) == ("1", "4", "3")
    assert (first["song_beat"], first["song_syllable"]) == ("4", "0")
    assert (first["voice_part"], first["safe_low"], first["safe_high"]) == ("tenor", "E3", "A4")
    assert (first["hard_low"], first["hard_high"]) == ("C3", "C5")
    assert (
        first["strong_beats"] == "0, 2"
        and first["beats_per_bar"] == "4"
        and first["key"] == "C major"
    )
    second = values(call, 1)
    assert call.asked[1]["part"] == "section2.1" and second["section"] == "chorus"
    assert (second["position"], second["song_beat"], second["song_syllable"], second["count"]) == (
        "2",
        "8",
        "3",
        "2",
    )


def test_the_sections_are_joined_into_one_song_counted_from_its_start() -> None:
    song_notes = json.loads(draft(Call(VERSE_TUNE, CHORUS_TUNE)))["notes"]
    assert [(n["pitch"], n["start"], n["beats"], n["syllable"]) for n in song_notes] == [
        ("E4", 4, 1, 0),
        ("F4", 5, 1, 1),
        ("G4", 6, 1, 2),
        ("A4", 8, 1, 3),
        ("G4", 9, 1, 4),
        ("A4", 12, 1, 5),
        ("G4", 13, 1, 6),
    ]


def test_a_section_repeated_with_the_same_words_and_chords_is_sung_the_same_and_not_asked_again() -> (
    None
):
    call = Call(VERSE_TUNE, CHORUS_TUNE)
    draft(call)
    assert len(call.asked) == 2


def test_a_repeated_section_over_other_chords_is_asked_for_again() -> None:
    call = Call(VERSE_TUNE, CHORUS_TUNE, CHORUS_TUNE)
    draft(call, harmony(last_chorus="G"))
    assert [asked["part"] for asked in call.asked] == ["section1.1", "section2.1", "section3.1"]


def test_each_section_hears_how_the_one_before_ended_and_a_chorus_how_high_the_verses_went() -> (
    None
):
    call = Call(VERSE_TUNE, CHORUS_TUNE, CHORUS_TUNE)
    draft(call, harmony(last_chorus="G"))
    assert "first sung section" in values(call, 0)["context"]
    chorus = values(call, 1)["context"]
    assert (
        "ended on G4" in chorus and "The verses reach up to G4" in chorus and "home note" in chorus
    )
    assert "no higher than C5" in chorus
    assert "ended on G4" in values(call, 2)["context"]


def test_a_chorus_with_no_verse_before_it_is_still_told_to_end_on_the_home_note() -> None:
    sheet_first = Call(CHORUS_TUNE)
    album = AlbumSpec("pop", songs=3)
    brief = BookBrief(BookKind.ALBUM, "a long drive", CAP, album=album)
    book = BookRun("run-1", brief, AlbumRecipes().plan(), Budget(cap=CAP), stage="melody")
    only = Harmony(
        (FormSection(SectionLabel.CHORUS, 1),),
        (ChordSpan(ChordSymbol.parse("F"), 0, Duration(BAR)),),
    )
    drafter(sheet_first).draft(
        book, GUARD, album, song(), LyricSheet("Rain Falls", (CHORUS,)), only, TENOR, POP, 1
    )  # type: ignore[arg-type]
    context = values(sheet_first, 0)["context"]
    assert "first sung section" in context and "home note" in context and "verses" not in context


def test_a_section_answer_that_cannot_be_read_is_asked_for_again_with_the_reason() -> None:
    call = Call("no json here", VERSE_TUNE, CHORUS_TUNE)
    draft(call, findings="the song is too short")
    assert [asked["part"] for asked in call.asked] == ["section1.1", "section1.2", "section2.1"]
    retry = str(call.asked[1]["findings"])
    assert retry.startswith("the song is too short; ") and "cannot be read" in retry


def test_a_section_answer_with_the_wrong_number_of_pitches_is_asked_for_again_with_the_reason() -> (
    None
):
    call = Call(pitches("E4"), VERSE_TUNE, CHORUS_TUNE)
    draft(call)
    assert call.asked[1]["findings"] == (
        "it gives 1 pitch(es) and the section has 3 syllables; give exactly 3, one for each numbered syllable, "
        "in order"
    )


def test_a_section_that_fails_every_try_stops_the_song_and_names_the_section() -> None:
    call = Call("no", "no", "no")
    with pytest.raises(ApplicationError) as stopped:
        draft(call)
    assert len(call.asked) == ModelSongMelodyDrafter.SECTION_ATTEMPTS == 3
    assert stopped.value.code == "ALBUM_MELODY_INVALID" and stopped.value.http_status == 422
    assert stopped.value.message.startswith(
        "song 1: the verse (sung section 1): the melody cannot be read"
    )


def test_every_blank_of_the_section_template_is_given_a_value() -> None:
    call = Call(VERSE_TUNE, CHORUS_TUNE)
    draft(call)
    template = TomlPromptLibrary().get(ModelSongMelodyDrafter.TEMPLATE)
    needed = {b for text in template.parts.values() for b in template.BLANK.findall(text)}
    assert all(needed <= values(call, index).keys() for index in range(len(call.asked)))


def test_a_pre_chorus_is_named_with_a_hyphen() -> None:
    pre = LyricSection(SectionLabel.PRE_CHORUS, CHORUS.lines)
    call = Call(CHORUS_TUNE)
    album = AlbumSpec("pop", songs=3)
    brief = BookBrief(BookKind.ALBUM, "a long drive", CAP, album=album)
    book = BookRun("run-1", brief, AlbumRecipes().plan(), Budget(cap=CAP), stage="melody")
    only = Harmony(
        (FormSection(SectionLabel.PRE_CHORUS, 1),),
        (ChordSpan(ChordSymbol.parse("F"), 0, Duration(BAR)),),
    )
    drafter(call).draft(
        book, GUARD, album, song(), LyricSheet("Rain Falls", (pre,)), only, TENOR, POP, 1
    )  # type: ignore[arg-type]
    assert values(call, 0)["section"] == "pre-chorus"


def test_the_melody_profile_says_how_the_genre_moves_and_whether_a_crowd_sings() -> None:
    def profile_for(**changes: object) -> str:
        call = Call(VERSE_TUNE, CHORUS_TUNE)
        draft(call, **changes)
        return values(call, 0)["melody_profile"]

    steps = profile_for(step_inertia=0.6, singalong=True)
    leaps = profile_for(step_inertia=0.1, singalong=False)
    assert steps.startswith("melodies that move mostly by step")
    assert steps.endswith("easy for a crowd to sing along to")
    assert leaps.startswith("melodies that mix steps and leaps")
    assert "sing along" not in leaps


def test_a_compound_meter_names_its_own_strong_beat() -> None:
    call = Call(pitches("A4", "G4"))
    album = AlbumSpec("pop", songs=3)
    brief = BookBrief(BookKind.ALBUM, "a long drive", CAP, album=album)
    book = BookRun("run-1", brief, AlbumRecipes().plan(), Budget(cap=CAP), stage="melody")
    only = Harmony(
        (FormSection(SectionLabel.CHORUS, 1),),
        (ChordSpan(ChordSymbol.parse("F"), 0, Duration(1440)),),
    )
    drafter(call).draft(
        book,
        GUARD,
        album,
        song(meter="6/8"),
        LyricSheet("Rain Falls", (CHORUS,)),
        only,
        TENOR,
        POP,
        1,
    )  # type: ignore[arg-type]
    assert values(call, 0)["strong_beats"] == "0" and values(call, 0)["section_beats"] == "3"


def test_each_section_is_made_into_a_score_of_its_own_and_checked_for_the_voice() -> None:
    assembler, check = Assembler(), Check()
    draft(Call(VERSE_TUNE, CHORUS_TUNE), assembler=assembler, check=check)
    lyrics, chords, sung, key, time, tempo = assembler.made[0]
    plan = song()
    assert lyrics == LyricSheet("Rain Falls", (VERSE,))
    assert chords == Harmony(
        (FormSection(SectionLabel.VERSE, 1),),
        (ChordSpan(ChordSymbol.parse("Am"), 0, Duration(BAR)),),
    )
    assert [(n.pitch.name, n.start_tick, n.syllable_index) for n in sung] == [  # type: ignore[attr-defined]
        ("E4", 0, 0),
        ("F4", 480, 1),
        ("G4", 960, 2),
    ]
    assert (key, time, tempo) == (plan.key, plan.time, plan.tempo)
    assert check.checked == [("score 1", TENOR), ("score 2", TENOR)]


def test_a_section_the_stage_checks_would_block_is_asked_for_again_with_the_problem() -> None:
    call = Call(VERSE_TUNE, VERSE_TUNE, CHORUS_TUNE)
    high = "1 note(s) are outside what the tenor voice can sing (C3 to C5), first D5 in bar 1"
    draft(call, findings="the song is too short", check=Check((high,)))
    assert [asked["part"] for asked in call.asked] == ["section1.1", "section1.2", "section2.1"]
    assert call.asked[1]["findings"] == f"the song is too short; {high}"
    assert call.asked[2]["findings"] == "the song is too short"


def test_a_section_the_stage_checks_block_every_time_stops_the_song_with_the_problem() -> None:
    blocked = ("the notes are wrong",)
    with pytest.raises(ApplicationError) as stopped:
        draft(Call(VERSE_TUNE, VERSE_TUNE, VERSE_TUNE), check=Check(blocked, blocked, blocked))
    assert stopped.value.message == "song 1: the verse (sung section 1): the notes are wrong"


def test_a_section_written_an_octave_above_the_voice_is_sung_where_the_voice_is() -> None:
    assembler = Assembler()
    high = pitches("E5", "F5", "G5")
    song_notes = json.loads(draft(Call(high, CHORUS_TUNE), assembler=assembler))["notes"]
    assert [n["pitch"] for n in song_notes][:3] == ["E4", "F4", "G4"]
    assert [n.pitch.name for n in assembler.made[0][2]] == ["E4", "F4", "G4"]  # type: ignore[attr-defined]


def test_the_rhythm_is_set_from_the_sections_syllables_and_shown_to_the_model_one_row_a_syllable() -> (
    None
):
    call, rhythm = Call(VERSE_TUNE, CHORUS_TUNE), Rhythm()
    draft(call, rhythm=rhythm)
    syllables, time, ticks = rhythm.asked[0]
    assert [(s.text, s.stress) for s in syllables] == [("wa", 1), ("ter", 0), ("runs", 1)]
    assert (time, ticks) == (song().time, BAR)
    assert values(call, 0)["rhythm"] == (
        "0 WA: beat 0, 1 beat, a strong beat, over Am\n"
        "1 ter: beat 1, 1 beat, over Am\n"
        "2 RUNS: beat 2, 1 beat, a strong beat, over Am"
    )


def test_a_syllable_held_longer_or_sung_where_no_chord_sounds_says_so() -> None:
    call = Call(CHORUS_TUNE)
    album = AlbumSpec("pop", songs=3)
    brief = BookBrief(BookKind.ALBUM, "a long drive", CAP, album=album)
    book = BookRun("run-1", brief, AlbumRecipes().plan(), Budget(cap=CAP), stage="melody")
    gap = Harmony(
        (FormSection(SectionLabel.CHORUS, 1),),
        (ChordSpan(ChordSymbol.parse("F"), 0, Duration(480)),),
    )

    class Long(Rhythm):
        def set(self, syllables, time, ticks) -> tuple[tuple[int, int], ...]:  # type: ignore[no-untyped-def]
            return ((0, 480), (480, 1440))

    drafter(call, rhythm=Long()).draft(
        book, GUARD, album, song(), LyricSheet("Rain Falls", (CHORUS,)), gap, TENOR, POP, 1
    )  # type: ignore[arg-type]
    assert values(call, 0)["rhythm"].splitlines()[1] == "1 FALLS: beat 1, 3 beats, over no chord"
