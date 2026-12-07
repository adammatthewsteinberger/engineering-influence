# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Checks each album stage's answer before it is stored."""

from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.genre_profile_library_interface import (
    GenreProfileLibraryInterface,
)
from engineering_influence.interfaces.stage_output_check_interface import StageOutputCheckInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.services.interfaces.album_concept_check_interface import (
    AlbumConceptCheckInterface,
)
from engineering_influence.services.interfaces.tracklist_check_interface import (
    TracklistCheckInterface,
)
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)


class AlbumOutputChecks(StageOutputCheckInterface):
    """The concept and the tracklist are each checked; a stage that breaks a rule raises ``STAGE_OUTPUT_INVALID`` naming
    up to five problems, gets one repair call, then stops with ``ALBUM_<STAGE>_INVALID``. An unknown genre is not a
    problem the model can repair, so ``GENRE_UNKNOWN`` goes straight up."""

    MAX_PROBLEMS_SHOWN: ClassVar[int] = 5
    REPAIRABLE: ClassVar[frozenset[str]] = frozenset({"concept", "tracklist"})

    def __init__(
        self,
        parser: TracklistParserInterface,
        concept: AlbumConceptCheckInterface,
        tracklist: TracklistCheckInterface,
        genres: GenreProfileLibraryInterface,
    ) -> None:
        """Parse tracklists with `parser`, apply the two checks, and read genres from `genres`."""
        self._parser = parser
        self._concept = concept
        self._tracklist = tracklist
        self._genres = genres

    def repairable(self, stage: str) -> bool:
        """Whether a failed stage may be asked again with the problems it had."""
        return stage in self.REPAIRABLE

    def final_code(self, stage: str) -> str:
        """The error code for a stage whose repair also fails the check."""
        if stage == "concept":
            return "ALBUM_CONCEPT_INVALID"
        return "ALBUM_TRACKLIST_INVALID"

    def check(self, stage: str, text: str, target_words: int | None) -> None:
        """Check the answer by itself, with no brief to read it against."""
        self._raise(stage, self._problems(stage, text, None))

    def check_for(self, brief: BookBrief, stage: str, text: str) -> None:
        """Check the answer against the album the brief asks for."""
        self._raise(stage, self._problems(stage, text, brief.album))

    def _raise(self, stage: str, problems: tuple[str, ...]) -> None:
        if problems:
            shown = "; ".join(problems[: self.MAX_PROBLEMS_SHOWN])
            raise ApplicationError(
                code="STAGE_OUTPUT_INVALID", message=f"{stage}: {shown}", http_status=422
            )

    def _problems(self, stage: str, text: str, album: AlbumSpec | None) -> tuple[str, ...]:
        if stage == "concept":
            return self._concept.problems(text)
        if stage == "tracklist":
            try:
                tracklist = self._parser.parse(text)
            except ValueError as error:
                return (str(error),)
            profile = None if album is None else self._genres.get(album.genre)
            return self._tracklist.problems(tracklist, album, profile)
        return ()
