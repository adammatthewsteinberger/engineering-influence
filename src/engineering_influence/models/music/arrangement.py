# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The band's parts for one song, and the seed that made them."""

from dataclasses import dataclass

from engineering_influence.models.music.band_track import BandTrack
from engineering_influence.models.music.interfaces.arrangement_interface import (
    ArrangementInterface,
)


@dataclass(frozen=True, slots=True)
class Arrangement(ArrangementInterface):
    """Every part has its own name and its own channel, so a part can be written, and rendered, alone."""

    seed: int
    tracks: tuple[BandTrack, ...]

    def __post_init__(self) -> None:
        """Refuse an arrangement with no parts, or parts that share a name or a channel."""
        seeded = (
            isinstance(self.seed, int)
            and not isinstance(self.seed, bool)
            and 0 <= self.seed < 2**64
        )
        tracks = (
            isinstance(self.tracks, tuple)
            and bool(self.tracks)
            and all(isinstance(t, BandTrack) for t in self.tracks)
        )
        if not (
            seeded
            and tracks
            and len({t.part for t in self.tracks}) == len(self.tracks)
            and len({t.channel for t in self.tracks}) == len(self.tracks)
        ):
            raise ValueError(
                "an arrangement has a 64-bit seed and at least one track, and no two tracks share a part name or a channel"
            )

    @property
    def parts(self) -> tuple[str, ...]:
        """The part names, in the order the tracks were given."""
        return tuple(t.part for t in self.tracks)

    def track(self, part: str) -> BandTrack:
        """The track for ``part``, or a ValueError."""
        for track in self.tracks:
            if track.part == part:
                return track
        raise ValueError(f"the arrangement has no part {part!r}")
