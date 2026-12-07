# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Finds ffmpeg: the one the ``audiobook`` extra bundles, else the one on ``PATH``."""

from collections.abc import Callable
from types import ModuleType

from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface


class BundledFfmpegFinder(ExecutableFinderInterface):
    """The name ``ffmpeg`` means the bundled binary when ``imageio_ffmpeg`` can find one, and anything else (a path
    ``EI_FFMPEG`` names, say) is looked up by ``finder`` as it is. The lookup happens when ffmpeg is wanted, not when the
    stage executors are built, because ``imageio_ffmpeg`` runs the candidate to check it (``ffmpeg -version``), outside the
    process runner and with the whole environment. ``IMAGEIO_FFMPEG_EXE``, which ``imageio_ffmpeg`` reads first, wins over
    the bundled binary; ``EI_FFMPEG`` wins over both.
    """

    NAME = "ffmpeg"

    def __init__(
        self, importer: Callable[[str], ModuleType], finder: ExecutableFinderInterface
    ) -> None:
        """Remember the importer that loads ``imageio_ffmpeg`` and the finder for every other name."""
        self._importer = importer
        self._finder = finder

    def find(self, name: str) -> str | None:
        """The path of the bundled ffmpeg for ``ffmpeg``, else what the finder makes of the name."""
        if name == self.NAME:
            try:
                bundled: str = self._importer("imageio_ffmpeg").get_ffmpeg_exe()
            except (ModuleNotFoundError, RuntimeError):
                return self._finder.find(name)
            return bundled
        return self._finder.find(name)
