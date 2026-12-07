# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""What an album asks of the voices that sing it."""

from dataclasses import dataclass

from engineering_influence.models.music.interfaces.casting_need_interface import (
    CastingNeedInterface,
)


@dataclass(frozen=True, slots=True)
class CastingNeed(CastingNeedInterface):
    """``release`` is True for a run that will be released, which needs commercial rights; the other flags say the album
    has religious, political or explicit content, which some banks forbid."""

    release: bool
    religious: bool = False
    political: bool = False
    explicit: bool = False

    def __post_init__(self) -> None:
        """Refuse a flag that is not a bool."""
        if any(
            flag is not True and flag is not False
            for flag in (self.release, self.religious, self.political, self.explicit)
        ):
            raise ValueError("release, religious, political and explicit are True or False")
