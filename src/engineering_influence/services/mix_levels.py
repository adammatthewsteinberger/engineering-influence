# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""How loud each part of a song sits in the mix."""

from typing import ClassVar

from engineering_influence.services.interfaces.mix_levels_interface import MixLevelsInterface


class MixLevels(MixLevelsInterface):
    """The voice stays where it is and the band sits under it: the drums and bass 6 dB down, every other instrument 9 dB.
    These are a starting balance, not a measured one, so the master stage's gain, which comes from the loudness of the
    whole mix, does not depend on them. A person who listens may want another; the table is the one place to change."""

    VOCAL: ClassVar[str] = "vocal"
    LEVELS: ClassVar[dict[str, float]] = {"vocal": 0.0, "drums": -6.0, "bass": -6.0}
    BAND: ClassVar[float] = -9.0

    def gain_db(self, part: str) -> float:
        """The gain for the part: its own level, or the band's when it has none."""
        return self.LEVELS.get(part, self.BAND)
