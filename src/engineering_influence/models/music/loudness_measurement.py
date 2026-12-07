# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The loudness of a recording as an ITU-R BS.1770 meter reads it."""

from dataclasses import dataclass
from math import isfinite

from engineering_influence.models.music.interfaces.loudness_measurement_interface import (
    LoudnessMeasurementInterface,
)


@dataclass(frozen=True, slots=True)
class LoudnessMeasurement(LoudnessMeasurementInterface):
    """``integrated`` and ``short_term_max`` are in LUFS, ``true_peak`` in dBTP. All are finite: a meter that read digital
    silence has nothing to report, and says so by failing instead."""

    integrated: float
    true_peak: float
    short_term_max: float

    def __post_init__(self) -> None:
        """Refuse a reading that is not a finite number."""
        values = (self.integrated, self.true_peak, self.short_term_max)
        if any(
            isinstance(v, bool) or not isinstance(v, int | float) or not isfinite(v) for v in values
        ):
            raise ValueError("a loudness measurement is made of finite numbers")
