# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The tracklist's mechanical checks against the brief and the genre profile."""

import re
from typing import ClassVar

from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.tracklist import Tracklist
from engineering_influence.services.interfaces.syllable_stress_interface import (
    SyllableStressInterface,
)
from engineering_influence.services.interfaces.tracklist_check_interface import (
    TracklistCheckInterface,
)


class TracklistCheck(TracklistCheckInterface):
    """The song count is what the brief asked for and each title is used once, in words the dictionary has: a title is
    sung in its chorus, and the singer cannot say a word the dictionary lacks, so a title such as ``Stille Nacht`` would
    stop the lyrics stage with no way out (album run 11). Each song's form, tempo and meter are
    ones the genre profile allows, and the songs add up to the album length when the brief gave one (within 15%). The
    song's own fields are checked when it is built; the key distances and the arousal arc are warnings the checks cannot
    yet report."""

    LENGTH_TOLERANCE_PERCENT = 15
    WORD: ClassVar[re.Pattern[str]] = re.compile("[^\\W\\d_]+(?:['\u2019][^\\W\\d_]+)*")

    def __init__(self, stress: SyllableStressInterface) -> None:
        """Ask `stress` whether the dictionary knows a title's words."""
        self._stress = stress

    def problems(
        self, tracklist: Tracklist, album: AlbumSpec | None, profile: GenreProfile | None
    ) -> tuple[str, ...]:
        """Every broken rule, naming the song. With no brief only the titles are checked."""
        found: list[str] = []
        titles: dict[str, int] = {}
        for song in tracklist.songs:
            first = titles.setdefault(song.title.strip().casefold(), song.number)
            if first != song.number:
                found.append(f"song {song.number} repeats the title of song {first}")
            unknown = [w for w in self.WORD.findall(song.title) if self._stress.of(w).estimated]
            if unknown:
                named = " and ".join(repr(w) for w in dict.fromkeys(unknown))
                found.append(
                    f"song {song.number}: the title {song.title!r} has {named}, which the singer cannot say because "
                    + f"{'it is' if len(set(unknown)) == 1 else 'they are'} not in the dictionary; the title is sung "
                    + "in its chorus, so use English words"
                )
        if album is None or profile is None:
            return tuple(found)
        if len(tracklist.songs) != album.songs:
            found.append(f"the brief asks for {album.songs} songs, not {len(tracklist.songs)}")
        for song in tracklist.songs:
            if song.form >= len(profile.forms):
                found.append(
                    f"song {song.number}: form {song.form} is not one of the {len(profile.forms)} {profile.name} forms"
                )
            if not profile.tempo_min <= song.bpm <= profile.tempo_max:
                found.append(
                    f"song {song.number}: {song.bpm} bpm is outside the {profile.name} range {profile.tempo_min} to {profile.tempo_max}"
                )
            if song.meter not in profile.meters:
                found.append(
                    f"song {song.number}: {song.meter} is not a {profile.name} meter ({', '.join(profile.meters)})"
                )
        if album.minutes is not None:
            total = sum(song.seconds for song in tracklist.songs)
            target = album.minutes * 60
            if abs(total - target) * 100 > target * self.LENGTH_TOLERANCE_PERCENT:
                found.append(f"the songs add up to {total} seconds, not about {target}")
        return tuple(found)
