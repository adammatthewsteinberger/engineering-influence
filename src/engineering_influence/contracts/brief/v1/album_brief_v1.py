# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Version 1 of the album settings inside a brief."""

from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    StringConstraints,
    model_validator,
)

from engineering_influence.contracts.brief.v1.interfaces.album_brief_v1_interface import (
    AlbumBriefV1Interface,
)
from engineering_influence.models.music.album_spec import AlbumSpec

NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class AlbumBriefV1(AlbumBriefV1Interface, BaseModel):
    """The genre, song count, preferred voice, length and content flag of an album.

    It is checked by the same rules as the model it becomes, so settings an album could not be made from are refused
    when the brief is read, not when the run starts."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    genre: NonBlank
    songs: StrictInt = Field(
        default=AlbumSpec.DEFAULT_SONGS, ge=AlbumSpec.MIN_SONGS, le=AlbumSpec.MAX_SONGS
    )
    voice: NonBlank | None = None
    minutes: StrictInt | None = Field(default=None, gt=0)
    explicit: StrictBool = False

    @model_validator(mode="after")
    def _check(self) -> "AlbumBriefV1":
        self.to_model()
        return self

    def to_model(self) -> AlbumSpec:
        """The same settings as the pure model a brief is built from."""
        return AlbumSpec(self.genre, self.songs, self.voice, self.minutes, self.explicit)
