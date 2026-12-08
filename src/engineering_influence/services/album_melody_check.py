# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Checks the score of one song of an album: its prosody, its range, its chords and its form."""

from engineering_influence.models.music.score import Score
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.services.interfaces.album_melody_check_interface import (
    AlbumMelodyCheckInterface,
)
from engineering_influence.services.interfaces.form_checker_interface import FormCheckerInterface
from engineering_influence.services.interfaces.harmony_checker_interface import (
    HarmonyCheckerInterface,
)
from engineering_influence.services.interfaces.prosody_checker_interface import (
    ProsodyCheckerInterface,
)
from engineering_influence.services.interfaces.range_checker_interface import (
    RangeCheckerInterface,
)


class AlbumMelodyCheck(AlbumMelodyCheckInterface):
    """Runs the four score checks and reports the blocking issues. A warning (a note outside the safe range, a stress
    on a weak beat) is not reported: a stage check can only block, and there is no place for warnings yet."""

    def __init__(
        self,
        prosody: ProsodyCheckerInterface,
        ranges: RangeCheckerInterface,
        harmony: HarmonyCheckerInterface,
        form: FormCheckerInterface,
    ) -> None:
        """Use the four checkers."""
        self._prosody = prosody
        self._ranges = ranges
        self._harmony = harmony
        self._form = form

    def problems(self, score: Score, voice: VoiceProfile) -> tuple[str, ...]:
        """The detail of each blocking issue, prosody first, then range, harmony and form."""
        issues = (
            *self._prosody.check(score),
            *self._ranges.check(score, voice),
            *self._harmony.check(score),
            *self._form.check(score),
        )
        return tuple(issue.detail for issue in issues if issue.blocking)

    def section_problems(self, score: Score, voice: VoiceProfile) -> tuple[str, ...]:
        """The blocking issues of prosody, range and harmony. A section is shorter than any song, so the form check,
        which blocks a song under 1:30, would block every section; the joined song is checked for its form."""
        issues = (
            *self._prosody.check(score),
            *self._ranges.check(score, voice),
            *self._harmony.check(score),
        )
        return tuple(issue.detail for issue in issues if issue.blocking)
