# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The mastering gate: the limits a mix and a master must meet before the next stage may use them."""

from collections.abc import Sequence
from math import isfinite
from typing import ClassVar

from engineering_influence.models.music.audio_facts import AudioFacts
from engineering_influence.models.music.loudness_measurement import LoudnessMeasurement
from engineering_influence.models.quality_issue import QualityIssue
from engineering_influence.services.interfaces.mastering_gate_interface import (
    MasteringGateInterface,
)


class MasteringGate(MasteringGateInterface):
    """**Blocking**: a true peak above the ceiling, NaN or infinite samples, clipping, and silence longer than six seconds
    (or a mix that is silent all through). **Warnings**: integrated loudness more than 1 LU from the target, a master whose
    loudest short-term reading is above -8 LUFS (over-compressed), and masters more than 1.5 LU apart.

    The physics limits (peak, clipping, silence) are the same for every genre; the loudness target is Spotify's
    playback reference, a convention and not a rule, which is why missing it only warns.
    """

    STAGE: ClassVar[str] = "master"
    MAX_SILENCE: ClassVar[float] = 6.0
    BAND: ClassVar[float] = 1.0
    MAX_SPREAD: ClassVar[float] = 1.5
    SHORT_TERM_CEILING: ClassVar[float] = -8.0

    def __init__(self, target_lufs: float = -14.0, true_peak: float = -1.0) -> None:
        """Gate against a loudness target (-30 to -5 LUFS) and a true-peak ceiling (-6 to 0 dBTP)."""
        if not (isfinite(target_lufs) and -30.0 <= target_lufs <= -5.0):
            raise ValueError("the loudness target is from -30 to -5 LUFS")
        if not (isfinite(true_peak) and -6.0 <= true_peak <= 0.0):
            raise ValueError("the true-peak ceiling is from -6 to 0 dBTP")
        self._target = target_lufs
        self._peak = true_peak

    def target_lufs(self) -> float:
        """The integrated loudness a master aims at."""
        return self._target

    def true_peak_limit(self) -> float:
        """The highest true peak, in dBTP, a master may have."""
        return self._peak

    def mix(self, facts: AudioFacts) -> tuple[QualityIssue, ...]:
        """Blocking issues of a mix: bad samples and silence."""
        issues = list(self._samples(facts))
        if facts.peak == 0:
            issues.append(self._issue("MIX_SILENT", "the mix is silent all through", True))
        return tuple(issues)

    def master(self, facts: AudioFacts, loudness: LoudnessMeasurement) -> tuple[QualityIssue, ...]:
        """Blocking issues and warnings of a master."""
        issues = list(self._samples(facts))
        if facts.clipped_samples:
            issues.append(
                self._issue("CLIPPING", f"{facts.clipped_samples} samples are at full scale", True)
            )
        if not loudness.true_peak <= self._peak:
            issues.append(
                self._issue(
                    "TRUE_PEAK",
                    f"the true peak is {loudness.true_peak:.1f} dBTP, over the {self._peak:.1f} dBTP ceiling",
                    True,
                )
            )
        if not abs(loudness.integrated - self._target) <= self.BAND:
            issues.append(
                self._issue(
                    "LOUDNESS_OFF_TARGET",
                    f"the integrated loudness is {loudness.integrated:.1f} LUFS, more than {self.BAND:g} LU from {self._target:.1f}",
                    False,
                )
            )
        if not loudness.short_term_max <= self.SHORT_TERM_CEILING:
            issues.append(
                self._issue(
                    "OVER_COMPRESSED",
                    f"the loudest short-term reading is {loudness.short_term_max:.1f} LUFS, above {self.SHORT_TERM_CEILING:.0f}",
                    False,
                )
            )
        return tuple(issues)

    def album(self, integrated: Sequence[float]) -> tuple[QualityIssue, ...]:
        """A warning when the quietest and loudest master are more than 1.5 LU apart."""
        if integrated and not max(integrated) - min(integrated) <= self.MAX_SPREAD:
            spread = max(integrated) - min(integrated)
            return (
                self._issue(
                    "ALBUM_LOUDNESS_SPREAD",
                    f"the masters span {spread:.1f} LU, more than {self.MAX_SPREAD:g}",
                    False,
                ),
            )
        return ()

    def _samples(self, facts: AudioFacts) -> tuple[QualityIssue, ...]:
        issues: list[QualityIssue] = []
        if facts.non_finite_samples:
            issues.append(
                self._issue(
                    "NON_FINITE", f"{facts.non_finite_samples} samples are NaN or infinite", True
                )
            )
        if facts.longest_silence_seconds > self.MAX_SILENCE:
            issues.append(
                self._issue(
                    "LONG_SILENCE",
                    f"{facts.longest_silence_seconds:.1f} seconds are silent, over the {self.MAX_SILENCE:g} second limit",
                    True,
                )
            )
        return tuple(issues)

    def _issue(self, code: str, detail: str, blocking: bool) -> QualityIssue:
        return QualityIssue(self.STAGE, code, detail, blocking)
