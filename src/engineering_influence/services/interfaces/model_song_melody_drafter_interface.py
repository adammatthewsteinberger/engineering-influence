# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for ModelSongMelodyDrafter."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.book_run import BookRun
    from engineering_influence.models.music.album_spec import AlbumSpec
    from engineering_influence.models.music.genre_profile import GenreProfile
    from engineering_influence.models.music.harmony import Harmony
    from engineering_influence.models.music.lyric_sheet import LyricSheet
    from engineering_influence.models.music.song_plan import SongPlan
    from engineering_influence.models.music.voice_profile import VoiceProfile
    from engineering_influence.services.interfaces.spend_guard_interface import SpendGuardInterface


class ModelSongMelodyDrafterInterface(ABC):
    """Asks a model for the tune of one song, a sung section at a time, and joins the sections into the song."""

    __slots__ = ()

    @abstractmethod
    def draft(
        self,
        run: BookRun,
        guard: SpendGuardInterface,
        album: AlbumSpec,
        plan: SongPlan,
        sheet: LyricSheet,
        harmony: Harmony,
        voice: VoiceProfile,
        profile: GenreProfile,
        try_number: int,
        findings: str = "",
    ) -> str:
        """The song's melody as ``{"notes": [..]}`` counted from its start, or ALBUM_MELODY_INVALID when a section's
        answer cannot be used after every try."""
