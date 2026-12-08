"""A song's words are held to the title and the form the tracklist chose, and to the lyric checker's blocking rules."""

import pytest
from album_fixtures import POP, tracklist

from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.services.album_lyrics_check import AlbumLyricsCheck
from engineering_influence.services.lyric_checker import LyricChecker
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.rhyme_classifier import RhymeClassifier
from engineering_influence.services.rhyme_key_finder import RhymeKeyFinder
from engineering_influence.services.rhyme_scheme_finder import RhymeSchemeFinder
from engineering_influence.services.syllable_stress import SyllableStress
from engineering_influence.services.tracklist_parser import TracklistParser

V, C, B = SectionLabel.VERSE, SectionLabel.CHORUS, SectionLabel.BRIDGE


def line(text: str) -> LyricLine:
    return LyricLine(tuple(LyricWord((word,)) for word in text.split()))


def sheet(title: str, *labels: SectionLabel) -> LyricSheet:
    lines = ("the sky is grey", "the clouds drift by", "I wait all day", "and watch the sky")
    chorus = ("rain falls down on me", "rain falls down on me", "set me free", "rain falls")
    return LyricSheet(
        title,
        tuple(
            LyricSection(label, tuple(line(t) for t in (chorus if label is C else lines)))
            for label in labels
        ),
    )


def plan(form: int = 1, title: str = "Rain Falls") -> SongPlan:
    return TracklistParser(ModelJson()).parse(tracklist(1, title=title, form=form)).songs[0]


@pytest.fixture
def check(real_pronunciations: PronunciationsInterface) -> AlbumLyricsCheck:
    keys = RhymeKeyFinder(real_pronunciations)
    checker = LyricChecker(
        SyllableStress(real_pronunciations), RhymeSchemeFinder(keys, RhymeClassifier())
    )
    return AlbumLyricsCheck(checker)


FORM_ONE = (V, C, V, C, B, C)  # pop form 1


def test_words_that_follow_the_title_and_form_have_no_problems(check: AlbumLyricsCheck) -> None:
    assert check.problems(sheet("Rain Falls", *FORM_ONE), plan(), POP) == ()


def test_a_form_with_an_intro_and_outro_is_sung_without_them(check: AlbumLyricsCheck) -> None:
    sung = (V, SectionLabel.PRE_CHORUS, C, V, SectionLabel.PRE_CHORUS, C, B, C)
    pre = sheet("Rain Falls", *sung)
    assert check.problems(pre, plan(form=0), POP) == ()
    played = sheet("Rain Falls", SectionLabel.INTRO, *sung, SectionLabel.OUTRO)
    assert any("sections" in p for p in check.problems(played, plan(form=0), POP))


def test_the_title_must_be_the_tracklists(check: AlbumLyricsCheck) -> None:
    found = check.problems(sheet("Rain Fall", *FORM_ONE), plan(), POP)
    assert any("title" in p and "Rain Falls" in p for p in found)
    assert check.problems(sheet("rain  falls!", *FORM_ONE), plan(), POP) == ()


def test_the_sections_must_follow_the_form(check: AlbumLyricsCheck) -> None:
    found = check.problems(sheet("Rain Falls", V, C, V, C), plan(), POP)
    assert len(found) == 1
    assert "verse, chorus, verse, chorus" in found[0]
    assert "verse, chorus, verse, chorus, bridge, chorus" in found[0]


def test_a_blocking_checker_issue_is_a_problem(check: AlbumLyricsCheck) -> None:
    found = check.problems(sheet("Rain Falls", *FORM_ONE), plan(title="Other Title"), POP)
    assert any("title" in p for p in found)
    wrong = LyricSheet(
        "Rain Falls",
        (
            LyricSection(V, (LyricLine((LyricWord(("r", "ai", "n")),)),)),
            LyricSection(C, (LyricLine((LyricWord(("rain",)), LyricWord(("falls",)))),)),
        ),
    )
    only = check.problems(wrong, plan(), POP)
    assert any("split into 3 syllables" in p for p in only)


def test_titles_in_other_scripts_and_accents_are_compared_as_written(
    check: AlbumLyricsCheck,
) -> None:
    assert any(
        "title" in p for p in check.problems(sheet("Maana", *FORM_ONE), plan(title="Mañana"), POP)
    )
    assert any(
        "title" in p for p in check.problems(sheet("День", *FORM_ONE), plan(title="Ночь"), POP)
    )


def test_an_intro_or_outro_with_words_is_told_plainly_to_be_left_out(
    check: AlbumLyricsCheck,
) -> None:
    played = sheet("Rain Falls", SectionLabel.INTRO, *FORM_ONE, SectionLabel.OUTRO)
    found = check.problems(played, plan(), POP)
    assert found[0] == (
        "the intro and outro are played, not sung: leave them out, and write only the sections "
        "verse, chorus, verse, chorus, bridge, chorus, in that order"
    )
    intro = check.problems(sheet("Rain Falls", SectionLabel.INTRO, *FORM_ONE), plan(), POP)
    assert intro[0].startswith("the intro is played, not sung: leave it out, and write only")
