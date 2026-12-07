# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Genre profiles from TOML files: the ones shipped in the wheel, then any the user adds."""

import tomllib
from collections.abc import Callable, Sequence
from importlib import resources
from pathlib import Path

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.genre_profile_library_interface import (
    GenreProfileLibraryInterface,
)
from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.services.interfaces.genre_profile_parser_interface import (
    GenreProfileParserInterface,
)


class TomlGenreProfileLibrary(GenreProfileLibraryInterface):
    """Reads ``genres/*.toml`` from the package, then every ``*.toml`` in each extra folder (the runtime passes the
    folders named in ``EI_GENRE_PROFILES``). A later file with the same ``name`` replaces an earlier one, so a user
    can reshape a shipped genre. Files load on the first call; a bad file fails the load and names itself."""

    def __init__(
        self,
        parser: GenreProfileParserInterface,
        extra_folders: Sequence[Path] = (),
        packaged: Callable[[], dict[str, str]] | None = None,
    ) -> None:
        """Parse with `parser`, read `extra_folders` after the packaged files, which `packaged` supplies as file name to text."""
        self._parser = parser
        self._extra = tuple(extra_folders)
        self._packaged = packaged or self._packaged_texts
        self._profiles: dict[str, GenreProfile] | None = None

    def names(self) -> tuple[str, ...]:
        """The names of every profile, sorted."""
        return tuple(sorted(self._load()))

    def get(self, name: str) -> GenreProfile:
        """The profile with this name."""
        profiles = self._load()
        if name not in profiles:
            raise ApplicationError(
                code="GENRE_UNKNOWN",
                message=f"no genre profile named {name!r}; the profiles are {', '.join(sorted(profiles))}",
                http_status=404,
            )
        return profiles[name]

    def _load(self) -> dict[str, GenreProfile]:
        if self._profiles is None:
            sources = list(self._packaged().items())
            for folder in self._extra:
                if not folder.is_dir():
                    raise self._invalid(str(folder), "is not a folder")
                for path in sorted(folder.glob("*.toml")):
                    if path.name.startswith(
                        "."
                    ):  # macOS leaves ._name.toml copies on external drives
                        continue
                    try:
                        sources.append((str(path), path.read_text(encoding="utf-8")))
                    except (OSError, UnicodeDecodeError) as error:
                        raise self._invalid(str(path), f"cannot be read ({error})") from error
            found: dict[str, GenreProfile] = {}
            for source, text in sources:
                profile = self._read(source, text)
                found[profile.name] = profile
            self._profiles = found
        return self._profiles

    def _read(self, source: str, text: str) -> GenreProfile:
        try:
            return self._parser.parse(tomllib.loads(text))
        except ValueError as error:  # a TOML error is a ValueError too
            raise self._invalid(source, str(error)) from error

    @staticmethod
    def _invalid(source: str, reason: str) -> ApplicationError:
        return ApplicationError(
            code="GENRE_PROFILE_INVALID",
            message=f"the genre profile {source} is not usable: {reason}",
            http_status=400,
        )

    @staticmethod
    def _packaged_texts() -> dict[str, str]:
        """The profiles shipped inside the wheel, by file name."""
        folder = resources.files("engineering_influence.infrastructure.music_profiles").joinpath(
            "genres"
        )
        return {
            item.name: item.read_text(encoding="utf-8")
            for item in sorted(folder.iterdir(), key=lambda i: i.name)
            if item.name.endswith(".toml")
        }
