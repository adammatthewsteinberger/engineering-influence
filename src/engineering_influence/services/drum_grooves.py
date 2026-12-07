# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The drum patterns a genre names, one bar at a time."""

from typing import ClassVar

from engineering_influence.models.music.time_signature import TimeSignature
from engineering_influence.services.interfaces.drum_grooves_interface import (
    DrumGroovesInterface,
)


class DrumGrooves(DrumGroovesInterface):
    """Each groove is a shape (a late kick or not, four on the floor or not, what the backbeat is struck with, what
    keeps time) laid over a layout of the meter. Four-four, three-four, six-eight and twelve-eight have layouts; any other
    meter gets a plain pulse (a kick on the first beat and a hat on every beat), because a genre may allow any meter.

    The patterns are straight: a genre's swing is the arranger's to apply, so a shuffle here is a backbeat with the
    same hits."""

    KICK, SIDE_STICK, SNARE, HAT, FOOT, OPEN_HAT, RIDE = 36, 37, 38, 42, 44, 46, 51
    EIGHTH: ClassVar[int] = 240
    # (beats, backbeats, kicks, the late kick of a four-four bar, the swing-brush ride pattern)
    LAYOUTS: ClassVar[dict[tuple[int, int], tuple[tuple[int, ...], ...]]] = {
        (4, 4): (
            (0, 480, 960, 1440),
            (480, 1440),
            (0, 960),
            (1200,),
            (0, 480, 720, 960, 1440, 1680),
        ),
        (3, 4): ((0, 480, 960), (480, 960), (0,), (), ()),
        (6, 8): ((0, 720), (720,), (0,), (), ()),
        (12, 8): ((0, 720, 1440, 2160), (720, 2160), (0, 1440), (), ()),
    }
    # (late kick, four on the floor, what the backbeat is, what keeps time)
    SHAPES: ClassVar[dict[str, tuple[bool, bool, str, str]]] = {
        "backbeat": (False, False, "snare", "eighths"),
        "shuffle": (False, False, "snare", "eighths"),
        "four_on_floor": (False, True, "snare", "offbeats"),
        "gospel_backbeat": (True, False, "snare", "eighths"),
        "pocket": (True, False, "snare", "quarters"),
        "folk_pulse": (False, False, "side", "none"),
        "swing_brushes": (False, False, "none", "ride"),
        "sparse": (False, False, "side_half", "none"),
        "half_time": (False, False, "snare_half", "quarters"),
    }

    def hits(self, groove: str, time: TimeSignature) -> tuple[tuple[int, int, int], ...]:
        """One bar of the groove, or a ValueError for a name nobody wrote."""
        if groove == "none":
            return ()
        if groove not in self.SHAPES:
            raise ValueError(f"there is no groove {groove!r}")
        late, floor, backbeat, keeping = self.SHAPES[groove]
        layout = self.LAYOUTS.get((time.numerator, time.denominator))
        if layout is None:
            unit = 4 * 480 // time.denominator
            layout = (tuple(range(0, time.ticks_per_bar, unit)), (), (0,), (), ())
        beats, backbeats, kicks, late_kicks, ride = layout
        found: set[tuple[int, int, int]] = set()
        half = backbeat.endswith("_half")  # half-time: one kick and one backbeat in the whole bar
        for tick in beats if floor else kicks[:1] if half else kicks + (late_kicks if late else ()):
            found.add((tick, self.KICK, 50 if keeping == "ride" else 100 if tick == 0 else 88))
        if backbeat != "none":
            struck = (beats[len(beats) // 2],) if half and backbeats else backbeats
            stick = backbeat.startswith("side")
            found.update(
                (t, self.SIDE_STICK if stick else self.SNARE, 72 if stick else 100) for t in struck
            )
        found.update(self._time_keeping(keeping, time, layout, ride))
        return tuple(sorted(found))

    def _time_keeping(
        self,
        keeping: str,
        time: TimeSignature,
        layout: tuple[tuple[int, ...], ...],
        ride: tuple[int, ...],
    ) -> list[tuple[int, int, int]]:
        """The hat or ride that keeps time, and the foot on the backbeats for brushes."""
        beats, backbeats = layout[0], layout[1]
        plain = not backbeats  # a meter with no layout: one pulse on every beat
        eighths = beats if plain else tuple(range(0, time.ticks_per_bar, self.EIGHTH))
        if keeping == "eighths":
            return [(t, self.HAT, 72 if t in beats else 56) for t in eighths]
        if keeping == "quarters":
            return [(t, self.HAT, 72) for t in beats]
        if keeping == "offbeats":
            return [(t, self.OPEN_HAT, 64) for t in eighths if t not in beats] or [
                (t, self.HAT, 72) for t in beats
            ]
        if keeping == "ride":
            return [(t, self.RIDE, 76) for t in ride or beats] + [
                (t, self.FOOT, 60) for t in backbeats
            ]
        return []
