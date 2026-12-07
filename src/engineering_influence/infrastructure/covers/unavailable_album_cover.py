# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The album cover of an install without Pillow: it says how to get one instead of failing at an import."""

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.album_cover_interface import AlbumCoverInterface


class UnavailableAlbumCover(AlbumCoverInterface):
    """Stands in for the painter when Pillow (the ``publishing`` extra) is not installed.

    The runtime wires the stage executors in every worker, and a worker that never makes an album must still start,
    so the painter is only imported when it is there. An album run that reaches the ``artwork`` stage without it
    fails with the way to install it.
    """

    __slots__ = ()

    def paint(self, title: str, palette: tuple[str, ...], seed: str) -> bytes:
        """Always refuses: there is nothing to paint with."""
        raise ApplicationError(
            code="STAGE_OUTPUT_INVALID",
            message="the album cover needs Pillow: pip install 'engineering-influence[publishing]'",
            http_status=422,
        )
