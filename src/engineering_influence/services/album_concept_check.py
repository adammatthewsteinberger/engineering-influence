# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The concept's mechanical checks: the fields are there and say something."""

from typing import Any, ClassVar

from engineering_influence.services.interfaces.album_concept_check_interface import (
    AlbumConceptCheckInterface,
)
from engineering_influence.services.interfaces.model_json_interface import ModelJsonInterface


class AlbumConceptCheck(AlbumConceptCheckInterface):
    """The concept is a JSON object. ``title``, ``arc`` and ``sequencing`` are text; ``themes`` and ``palette`` are
    lists of text; ``religious`` and ``political`` are true or false, because casting reads them. Whether the arc is a
    good one stays with a listener."""

    TEXT: ClassVar[tuple[str, ...]] = ("title", "arc", "sequencing")
    LISTS: ClassVar[tuple[str, ...]] = ("themes", "palette")
    FLAGS: ClassVar[tuple[str, ...]] = ("religious", "political")

    def __init__(self, document: ModelJsonInterface) -> None:
        """Read the JSON with `document`."""
        self._document = document

    def problems(self, text: str) -> tuple[str, ...]:
        """Every missing or empty field."""
        try:
            data = self._document.load(text)
        except ValueError as error:
            return (str(error),)
        found = [
            f"the concept needs '{name}' as text"
            for name in self.TEXT
            if not self._text(data.get(name))
        ]
        found += [
            f"the concept needs '{name}' as a list of text"
            for name in self.LISTS
            if not self._list(data.get(name))
        ]
        found += [
            f"the concept needs '{name}' as true or false"
            for name in self.FLAGS
            if type(data.get(name)) is not bool
        ]
        return tuple(found)

    @staticmethod
    def _text(value: Any) -> bool:
        return isinstance(value, str) and bool(value.strip())

    @classmethod
    def _list(cls, value: Any) -> bool:
        return isinstance(value, list) and bool(value) and all(cls._text(item) for item in value)
