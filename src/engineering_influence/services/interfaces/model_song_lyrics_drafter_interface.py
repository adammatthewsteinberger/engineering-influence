# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: writes the words of one song of an album from the tracklist's plan for it."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.book_run import BookRun
    from engineering_influence.models.music.album_spec import AlbumSpec
    from engineering_influence.models.music.genre_profile import GenreProfile
    from engineering_influence.models.music.song_plan import SongPlan
    from engineering_influence.services.interfaces.spend_guard_interface import SpendGuardInterface


class ModelSongLyricsDrafterInterface(ABC):
    """One song per call. An adapter calls a model; the domain never does."""

    __slots__ = ()

    @abstractmethod
    def draft(
        self,
        run: BookRun,
        guard: SpendGuardInterface,
        album: AlbumSpec,
        plan: SongPlan,
        concept: str,
        tracklist: str,
        profile: GenreProfile,
        try_number: int,
        findings: str = "",
    ) -> str:
        """The model's answer: a JSON lyric sheet. Raise an ApplicationError when no usable answer comes back.

        ``guard`` is one spend guard for the whole stage, so every song and every repair is priced against what the stage
        has already spent.

        ``findings`` is empty for a first draft. On a second draft it names the problems the first one failed; it is text
        the model wrote, and an adapter must send it as evidence, not instructions.
        """
