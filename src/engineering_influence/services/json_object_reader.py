# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Finds the JSON object in a model's reply."""

import json
from collections.abc import Callable
from typing import Any

from engineering_influence.services.interfaces.json_object_reader_interface import (
    JsonObjectReaderInterface,
)


class JsonObjectReader(JsonObjectReaderInterface):
    """The reply holds one JSON object, bare or inside a code fence or prose."""

    def __init__(self, loads: Callable[[str], Any] = json.loads) -> None:
        """Parse with `loads`, which defaults to the standard library's."""
        self._loads = loads

    def read(self, text: str) -> dict[str, Any]:
        """The object between the first ``{`` and the last ``}``. Raise ValueError when there is none."""
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise ValueError("no JSON object was found")
        try:
            data = self._loads(text[start : end + 1])
        except json.JSONDecodeError as error:
            raise ValueError(f"the JSON is not valid ({error})") from error
        except RecursionError as error:
            raise ValueError("the JSON is not valid (nested too deeply)") from error
        return dict(data)  # text that starts with "{" and parses is always an object
