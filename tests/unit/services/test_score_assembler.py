import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.pronunciations_interface import PronunciationsInterface
from engineering_influence.models.music.chord_span import ChordSpan
from engineering_influence.models.music.chord_symbol import ChordSymbol
from engineering_influence.models.music.duration import Duration
from engineering_influence.models.music.form_section import FormSection
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.key_signature import KeySignature
from engineering_influence.models.music.lyric_line import LyricLine
from engineering_influence.models.music.lyric_section import LyricSection
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.lyric_word import LyricWord
from engineering_influence.models.music.note import Note
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.models.music.tempo import Tempo
from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.score_assembler import ScoreAssembler
from engineering_influence.services.syllable_stress import SyllableStress

BAR = 1920


def lyrics(*lines: str) -> LyricSheet:
    return LyricSheet(
        "Rain",
        (
            LyricSection(
                SectionLabel.VERSE,
                tuple(
                    LyricLine(tuple(LyricWord(tuple(w.split("-"))) for w in line.split()))
                    for line in lines
                ),
            ),
        ),
    )


HARMONY = Harmony(
    (FormSection(SectionLabel.VERSE, 2),),
    (
        ChordSpan(ChordSymbol("C"), 0, Duration(BAR)),
        ChordSpan(ChordSymbol("G"), BAR, Duration(BAR)),
    ),
)


def sing(*indices: int | None) -> tuple[Note, ...]:
    return tuple(Note(Pitch(60), 480 * n, Duration(480), index) for n, index in enumerate(indices))


@pytest.fixture
def assembler(pronunciations: PronunciationsInterface) -> ScoreAssembler:
    return ScoreAssembler(SyllableStress(pronunciations))


def assemble(assembler: ScoreAssembler, sheet: LyricSheet, notes: tuple[Note, ...]):  # type: ignore[no-untyped-def]
    return assembler.assemble(
        sheet, HARMONY, notes, KeySignature("C", "major"), TimeSignature(4, 4), Tempo(120)
    )


def test_every_lyric_syllable_gets_its_stress_and_its_place_in_the_line(
    assembler: ScoreAssembler,
) -> None:
    score = assemble(assembler, lyrics("the rain", "wa-ter"), sing(0, 1, 2, 3))
    assert score.title == "Rain"
    assert score.syllables == (
        Syllable("the", 0, True, True, False),
        Syllable("rain", 1, False, True, True),
        Syllable("wa", 1, False, True, False),
        Syllable("ter", 0, False, False, True),
    )


def test_a_held_note_does_not_carry_a_new_syllable(assembler: ScoreAssembler) -> None:
    score = assemble(assembler, lyrics("the rain"), sing(0, 1, None))
    assert len(score.groups()) == 2


def test_a_word_split_oddly_still_gets_a_pattern(assembler: ScoreAssembler) -> None:
    score = assemble(assembler, lyrics("water into t-he"), sing(0, 1, 2, 3))
    assert [(s.text, s.stress) for s in score.syllables] == [
        ("water", 1),  # known as two syllables, sung as one: primary stress
        ("into", 0),  # a function word sung as one syllable: no stress
        ("t", 1),  # sung as two: primary on the first
        ("he", 0),
    ]


def test_a_melody_that_misses_a_syllable_is_a_lyric_mismatch(assembler: ScoreAssembler) -> None:
    with pytest.raises(ApplicationError) as caught:
        assemble(assembler, lyrics("the rain"), sing(0))
    assert caught.value.code == "SCORE_LYRIC_MISMATCH"
    assert caught.value.http_status == 422
    assert "carries 1 syllables and the lyrics have 2" in caught.value.message


def test_a_melody_that_sings_syllables_out_of_order_is_a_lyric_mismatch(
    assembler: ScoreAssembler,
) -> None:
    with pytest.raises(ApplicationError) as caught:
        assemble(assembler, lyrics("the rain"), sing(1, 0))
    assert caught.value.code == "SCORE_LYRIC_MISMATCH"


def test_a_score_that_does_not_fit_together_is_invalid(assembler: ScoreAssembler) -> None:
    with pytest.raises(ApplicationError) as caught:
        assemble(
            assembler, lyrics("the rain"), (sing(0)[0], Note(Pitch(60), 240, Duration(480), 1))
        )
    assert caught.value.code == "SCORE_INVALID"
    assert caught.value.http_status == 422


def test_a_first_note_that_holds_nothing_is_a_lyric_mismatch(assembler: ScoreAssembler) -> None:
    with pytest.raises(ApplicationError) as caught:
        assemble(assembler, lyrics("the rain"), sing(None, 0, 1))
    assert caught.value.code == "SCORE_LYRIC_MISMATCH"
    assert "out of order or repeated" in caught.value.message


def test_the_syllables_can_be_asked_for_without_a_melody(assembler: ScoreAssembler) -> None:
    assert [s.text for s in assembler.syllables(lyrics("the rain", "wa-ter"))] == [
        "the",
        "rain",
        "wa",
        "ter",
    ]
