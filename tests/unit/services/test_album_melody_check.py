"""AlbumMelodyCheck: the blocking issues of the four score checks, and nothing else."""

from collections.abc import Callable

from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.score import Score
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.services.album_melody_check import AlbumMelodyCheck
from engineering_influence.services.form_checker import FormChecker
from engineering_influence.services.harmony_checker import HarmonyChecker
from engineering_influence.services.metric_grid import MetricGrid
from engineering_influence.services.prosody_checker import ProsodyChecker
from engineering_influence.services.range_checker import RangeChecker

TENOR = VoiceProfile(
    VoicePart.TENOR, Pitch.parse("C3"), Pitch.parse("C5"), Pitch.parse("E3"), Pitch.parse("A4")
)


class Says:
    """A checker that reports fixed issues, whichever way it is called."""

    def __init__(self, *issues: QualityIssue) -> None:
        self.issues = issues

    def check(self, score: Score, voice: VoiceProfile | None = None) -> tuple[QualityIssue, ...]:
        return self.issues


def issue(stage: str, detail: str, blocking: bool) -> QualityIssue:
    return QualityIssue(stage, "X", detail, blocking)


def test_only_blocking_issues_are_reported_in_the_order_of_the_checks(
    build_score: Callable[..., Score],
) -> None:
    check = AlbumMelodyCheck(
        Says(issue("prosody", "a", True), issue("prosody", "warn", False)),  # type: ignore[arg-type]
        Says(issue("range", "b", True)),  # type: ignore[arg-type]
        Says(issue("harmony", "warn", False)),  # type: ignore[arg-type]
        Says(issue("form", "c", True)),  # type: ignore[arg-type]
    )
    assert check.problems(build_score([(60, 0, 480, 0)]), TENOR) == ("a", "b", "c")


def test_the_real_checkers_block_a_note_no_voice_reaches_and_a_song_that_is_too_short(
    build_score: Callable[..., Score],
) -> None:
    check = AlbumMelodyCheck(
        ProsodyChecker(MetricGrid()), RangeChecker(), HarmonyChecker(MetricGrid()), FormChecker()
    )
    found = check.problems(build_score([(100, 0, 480, 0)]), TENOR)
    assert len(found) == 2
    assert "outside what the tenor voice can sing" in found[0]
    assert "a release needs 1:30" in found[1]


def test_a_section_is_checked_for_everything_but_the_length_of_a_whole_song(
    build_score: Callable[..., Score],
) -> None:
    check = AlbumMelodyCheck(
        Says(issue("prosody", "a", True)),  # type: ignore[arg-type]
        Says(issue("range", "b", True)),  # type: ignore[arg-type]
        Says(issue("harmony", "c", True), issue("harmony", "warn", False)),  # type: ignore[arg-type]
        Says(issue("form", "too short", True)),  # type: ignore[arg-type]
    )
    assert check.section_problems(build_score([(60, 0, 480, 0)]), TENOR) == ("a", "b", "c")


def test_the_real_checkers_pass_a_short_section_a_voice_can_sing(
    build_score: Callable[..., Score],
) -> None:
    check = AlbumMelodyCheck(
        ProsodyChecker(MetricGrid()), RangeChecker(), HarmonyChecker(MetricGrid()), FormChecker()
    )
    assert check.section_problems(build_score([(60, 0, 480, 0)]), TENOR) == ()
