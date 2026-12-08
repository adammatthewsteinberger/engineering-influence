"""ScoreJson: a score is stored in ticks and reads back exactly; text that is not a score is refused."""

import json
from collections.abc import Callable

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.section_label import SectionLabel
from engineering_influence.models.music.syllable import Syllable
from engineering_influence.services.score_json import ScoreJson


def sample(build_score: Callable[..., Score]) -> Score:
    return build_score(
        [(64, 0, 960, 0), (62, 960, 480, 1), (60, 1440, 480, None), (67, 1920, 960, 2)],
        (
            Syllable("wa", 1, False, True, False),
            Syllable("ter", 0, False, False, False),
            Syllable("don't", 1, True, True, True),
        ),
        form=[(SectionLabel.INTRO, 1), (SectionLabel.VERSE, 1)],
        chords=[("Am7/G", 0, 1920), ("F", 1920, 960), ("G", 2880, 960)],
        bpm=96,
        key=("A", "minor"),
    )


def test_the_stored_text_holds_ticks_so_nothing_is_rounded(
    build_score: Callable[..., Score],
) -> None:
    data = json.loads(ScoreJson().dumps(sample(build_score)))
    assert data["bpm"] == 96 and data["key"] == {"tonic": "A", "mode": "minor"}
    assert data["time"] == {"numerator": 4, "denominator": 4}
    assert data["form"] == [{"label": "intro", "bars": 1}, {"label": "verse", "bars": 1}]
    assert data["chords"][0] == {"chord": "Am7/G", "start": 0, "ticks": 1920}
    assert data["notes"][2] == {"pitch": "C4", "start": 1440, "ticks": 480, "syllable": None}
    assert data["syllables"][2]["function_word"] is True


def test_the_stored_text_reads_back_to_the_same_score(build_score: Callable[..., Score]) -> None:
    score = sample(build_score)
    assert ScoreJson().loads(ScoreJson().dumps(score)) == score


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        "[]",
        "null",
        "{}",
        '{"title": "x"}',
    ],
)
def test_text_that_is_not_a_score_is_refused(text: str) -> None:
    with pytest.raises(ApplicationError) as caught:
        ScoreJson().loads(text)
    assert caught.value.code == "SCORE_INVALID" and caught.value.http_status == 422
    assert "cannot be read" in caught.value.message


def test_a_score_with_a_part_that_is_wrong_is_refused(build_score: Callable[..., Score]) -> None:
    data = json.loads(ScoreJson().dumps(sample(build_score)))
    data["notes"][0]["pitch"] = "H9"
    with pytest.raises(ApplicationError) as caught:
        ScoreJson().loads(json.dumps(data))
    assert "not a pitch name" in caught.value.message
