"""BundledFfmpegFinder: ``ffmpeg`` is the bundled binary when there is one, else what the PATH finder says; other names are the finder's."""

from types import ModuleType

from engineering_influence.infrastructure.tools.bundled_ffmpeg_finder import BundledFfmpegFinder
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface


class Path(ExecutableFinderInterface):
    def __init__(self) -> None:
        self.asked: list[str] = []

    def find(self, name: str) -> str | None:
        self.asked.append(name)
        return f"/usr/bin/{name}"


class Bundled(ModuleType):
    def get_ffmpeg_exe(self) -> str:
        return "/bundled/ffmpeg"


class Unbundled(ModuleType):
    def get_ffmpeg_exe(self) -> str:
        raise RuntimeError("no binary for this platform")


def finder(module: ModuleType | None, path: Path) -> BundledFfmpegFinder:
    def importer(name: str) -> ModuleType:
        if module is None:
            raise ModuleNotFoundError(name)
        return module

    return BundledFfmpegFinder(importer, path)


def test_the_bundled_binary_is_ffmpeg_when_there_is_one() -> None:
    path = Path()
    assert finder(Bundled("imageio_ffmpeg"), path).find("ffmpeg") == "/bundled/ffmpeg"
    assert path.asked == []


def test_without_the_extra_or_a_binary_for_this_platform_ffmpeg_is_the_one_on_the_path() -> None:
    for module in (None, Unbundled("imageio_ffmpeg")):
        path = Path()
        assert finder(module, path).find("ffmpeg") == "/usr/bin/ffmpeg"
        assert path.asked == ["ffmpeg"]


def test_any_other_name_is_the_path_finders_and_the_bundle_is_not_asked() -> None:
    path = Path()
    assert finder(Bundled("imageio_ffmpeg"), path).find("/opt/ffmpeg") == "/usr/bin//opt/ffmpeg"
    assert path.asked == ["/opt/ffmpeg"]
