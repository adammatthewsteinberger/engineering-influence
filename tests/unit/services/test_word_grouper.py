from collections.abc import Callable

from engineering_influence.models.music.score import Score
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.services.word_grouper import WordGrouper


def test_a_word_is_a_syllable_that_starts_one_and_those_that_follow(
    build_score: Callable[..., Score],
) -> None:
    syllables = (
        Syllable("wa", 1),
        Syllable("ter", 0, starts_word=False),
        Syllable("runs", 1),
    )
    score = build_score([(60, 0, 480, 0), (62, 480, 480, 1), (64, 960, 480, 2)], syllables)
    assert WordGrouper().words(score) == ((0, 1), (2,))


def test_a_first_syllable_that_does_not_start_a_word_still_opens_one(
    build_score: Callable[..., Score],
) -> None:
    score = build_score([(60, 0, 480, 0)], (Syllable("ter", 0, starts_word=False),))
    assert WordGrouper().words(score) == ((0,),)
