"""AlbumHarmonyCheck: the form, the length, the grid, the borrowed chords and the room for the words."""

from album_fixtures import POP, tracklist

from engineering_influence.models.music.chord_span import ChordSpan
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.form_section import FormSection
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.services.album_harmony_check import AlbumHarmonyCheck
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.tracklist_parser import TracklistParser

BAR = 1920
V, C, B = SectionLabel.VERSE, SectionLabel.CHORUS, SectionLabel.BRIDGE
FORM = (V, C, V, C, B, C)  # pop form 1
BARS = (12, 13, 12, 13, 12, 13)  # 75 bars of 4/4 at 90 bpm is 200 seconds


def plan(**changes: object) -> SongPlan:
    return TracklistParser(ModelJson()).parse(tracklist(1, **{"form": 1, **changes})).songs[0]


def harmony(
    form: tuple[SectionLabel, ...] = FORM,
    bars: tuple[int, ...] = BARS,
    names: tuple[str, ...] = ("C", "F", "G", "Am"),
) -> Harmony:
    total = sum(bars)
    spans = tuple(
        ChordSpan(ChordSymbol.parse(names[i % len(names)]), i * BAR, Duration(BAR))
        for i in range(total)
    )
    return Harmony(tuple(FormSection(x, n) for x, n in zip(form, bars, strict=True)), spans)


def words(syllables: int = 20, form: tuple[SectionLabel, ...] = FORM) -> LyricSheet:
    line = LyricLine((LyricWord(tuple(["la"] * syllables)),))
    return LyricSheet("Song 1", tuple(LyricSection(x, (line,)) for x in form))


def problems(
    chords: Harmony, sheet: LyricSheet | None = None, **changes: object
) -> tuple[str, ...]:
    return AlbumHarmonyCheck().problems(chords, sheet or words(), plan(**changes), POP)


def test_a_chart_that_follows_the_plan_has_no_problems() -> None:
    assert problems(harmony()) == ()


def test_the_sections_must_be_the_form_the_tracklist_chose() -> None:
    found = problems(harmony(FORM[:-1], BARS[:-1]), words(form=FORM[:-1]))
    assert any(
        p.startswith(
            "the sections must be, in order: verse, chorus, verse, chorus, bridge, chorus;"
        )
        and p.endswith("the harmony has verse, chorus, verse, chorus, bridge")
        for p in found
    )


def test_the_song_must_run_about_as_long_as_planned() -> None:
    found = problems(harmony(bars=(6, 6, 6, 6, 6, 6)))
    assert found == (
        (
            "the harmony is 36 bars, which runs 96 seconds; the song should run between 160 and 240 "
            "seconds, which is about 75 bars"
        ),
    )


def test_the_planned_length_is_cut_to_the_limits_of_a_release() -> None:
    # 90 seconds planned allows 72 to 108, cut to 90 to 108: 33 bars is 88 seconds, 34 bars is 91.
    assert problems(harmony(bars=(5, 5, 5, 6, 6, 6)), seconds=90) != ()
    assert problems(harmony(bars=(5, 5, 6, 6, 6, 6)), seconds=90) == ()


def test_three_chords_to_a_4_4_bar_do_not_fit_the_grid() -> None:
    thirds = tuple(
        ChordSpan(ChordSymbol.parse(n), 640 * i, Duration(640)) for i, n in enumerate("CFG")
    )
    base = harmony()
    spans = (*thirds, *(s for s in base.chords if s.start_tick >= BAR))
    found = problems(Harmony(base.form, spans))
    assert found == (
        (
            "3 chord(s) do not fit the grid of a 64th note, first in bar 1; "
            "share a 4/4 bar between one, two or four chords"
        ),
    )


def test_chords_that_leave_the_key_are_limited_by_the_genre() -> None:
    found = problems(harmony(names=("C", "Db", "Eb", "F#")))
    assert found == ("3 chords leave the key of C major (Db, Eb, F#); Pop allows 2",)
    assert problems(harmony(names=("C", "Db", "Eb", "G"))) == ()


def test_a_minor_key_is_held_to_its_own_scale() -> None:
    assert problems(harmony(names=("Am", "F", "G", "C")), key="A minor") == ()
    assert len(problems(harmony(names=("C", "Db", "Eb", "F#")), key="A minor")) == 1


def test_a_section_must_have_room_for_its_words() -> None:
    found = problems(harmony(bars=(2, 13, 12, 13, 12, 36)), words(30))
    assert found[0] == "the verse has 30 syllables and 2 bars hold at most 24; give it more bars"


def test_the_words_of_a_song_with_a_wrong_form_are_not_measured_against_it() -> None:
    found = problems(harmony(FORM[:-1], BARS[:-1]), words(syllables=99, form=FORM[:-1]))
    assert not any("syllables" in p for p in found)


def test_an_intro_and_an_outro_are_played_not_sung() -> None:
    long_form = POP.forms[0]
    sung = words(
        form=tuple(x for x in long_form if x not in (SectionLabel.INTRO, SectionLabel.OUTRO))
    )
    chords = harmony(long_form, (4, 8, 4, 8, 8, 4, 8, 8, 8, 4))
    assert AlbumHarmonyCheck().problems(chords, sung, plan(form=0), POP) == ()
