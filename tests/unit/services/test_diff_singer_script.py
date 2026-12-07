import json
from collections.abc import Callable

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.services.diff_singer_script import DiffSingerScript
from engineering_influence.services.word_grouper import WordGrouper
from engineering_influence.services.word_phonemes import WordPhonemes

SYMBOLS = {
    p: p.lower() for p in ("W", "AO", "T", "ER", "R", "EY", "N", "P", "AH", "L", "S", "IH", "NG")
}
WORDS = (Syllable("wa", 1), Syllable("ter", 0, starts_word=False), Syllable("rain", 1))


def script(pronunciations: object, symbols: dict[str, str] | None = None) -> DiffSingerScript:
    return DiffSingerScript(WordGrouper(), WordPhonemes(pronunciations), symbols or SYMBOLS)  # type: ignore[arg-type]


def test_one_phrase_lists_phonemes_notes_durations_and_slurs(
    build_score: Callable[..., Score], pronunciations: object
) -> None:
    score = build_score(
        [(60, 0, 480, 0), (62, 480, 480, 1), (64, 960, 480, None), (65, 1440, 480, 2)], WORDS
    )
    [phrase] = json.loads(script(pronunciations).write(score))
    assert phrase == {
        "offset": 0.0,
        "text": "water rain",
        "ph_seq": "w ao t er r ey n",
        "ph_num": "2 2 3",
        "note_seq": "C4 D4 E4 F4",
        "note_dur": "0.5 0.5 0.5 0.5",
        "note_slur": "0 0 1 0",
    }


def test_a_long_rest_starts_a_new_phrase_with_its_own_offset(
    build_score: Callable[..., Score], pronunciations: object
) -> None:
    score = build_score([(60, 0, 480, 0), (62, 480, 480, 1), (64, 2400, 480, 2)], WORDS, bpm=120)
    first, second = json.loads(script(pronunciations).write(score))
    assert first["text"] == "water" and second["text"] == "rain"
    assert (first["offset"], second["offset"]) == (0.0, 2.5)


def test_a_short_rest_stays_in_the_phrase_as_sp(
    build_score: Callable[..., Score], pronunciations: object
) -> None:
    score = build_score([(60, 0, 480, 0), (62, 480, 480, 1), (64, 1200, 480, 2)], WORDS, bpm=120)
    [phrase] = json.loads(script(pronunciations).write(score))
    assert phrase["ph_seq"] == "w ao t er SP r ey n"
    assert phrase["ph_num"] == "2 2 1 3"
    assert phrase["note_seq"] == "C4 D4 rest E4"
    assert phrase["note_dur"] == "0.5 0.5 0.25 0.5"
    assert phrase["note_slur"] == "0 0 0 0"


def test_a_leading_rest_puts_the_first_note_at_its_offset(
    build_score: Callable[..., Score], pronunciations: object
) -> None:
    score = build_score([(60, 960, 480, 0), (62, 1440, 480, 1)], WORDS[:2], bpm=120)
    [phrase] = json.loads(script(pronunciations).write(score))
    assert phrase["offset"] == 1.0


@pytest.mark.parametrize(
    "notes, syllables",
    [
        ([(60, 0, 480, 0), (62, 480, 480, None), (64, 2400, 480, None)], (Syllable("rain", 1),)),
        ([(60, 0, 480, 0), (62, 480, 480, None), (64, 1200, 480, None)], (Syllable("rain", 1),)),
        ([(60, 0, 480, 0), (62, 2400, 480, 1)], WORDS[:2]),
    ],
)
def test_a_rest_inside_a_word_or_before_a_held_note_is_refused(
    build_score: Callable[..., Score],
    pronunciations: object,
    notes: list[tuple[int, int, int, int | None]],
    syllables: tuple[Syllable, ...],
) -> None:
    score = build_score(notes, syllables)
    with pytest.raises(ApplicationError) as caught:
        script(pronunciations).write(score)
    assert caught.value.code == "SCORE_UNWRITABLE"
    assert "inside a word or before a held note" in caught.value.message


def test_a_phone_the_bank_map_lacks_is_refused(
    build_score: Callable[..., Score], pronunciations: object
) -> None:
    score = build_score([(60, 0, 480, 0), (62, 480, 480, 1)], WORDS[:2])
    with pytest.raises(ApplicationError) as caught:
        script(pronunciations, {"W": "w"}).write(score)
    assert caught.value.code == "SCORE_UNWRITABLE"
    assert "'AO'" in caught.value.message


def test_an_unknown_word_is_refused(
    build_score: Callable[..., Score], pronunciations: object
) -> None:
    score = build_score([(60, 0, 480, 0)], (Syllable("zzzq", 1),))
    with pytest.raises(ApplicationError) as caught:
        script(pronunciations).write(score)
    assert "does not know it" in caught.value.message
