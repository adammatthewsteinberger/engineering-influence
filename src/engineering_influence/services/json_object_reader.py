# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Finds the JSON object in a model's reply."""

import json
import re
from collections.abc import Callable
from typing import Any, ClassVar

from engineering_influence.services.interfaces.json_object_reader_interface import (
    JsonObjectReaderInterface,
)


class JsonObjectReader(JsonObjectReaderInterface):
    """The reply holds one JSON object, bare or inside a code fence or prose.

    A model sometimes writes a list's objects as one object with its keys repeated (``[{"label": "verse", "lines": [..],
    "label": "chorus", "lines": [..]}]``), which a JSON parser reads as only the last of them. Inside a list such an
    object is split into the objects it runs together, a new one starting wherever a key repeats. Anywhere else a
    repeated key keeps its last value, as JSON does.

    A model also leaves each object in a list unclosed (``[{"label": "verse", "lines": [..], {"label": ..``): album
    runs 12 and 14 lost a draft each to it. When the text does not parse, a ``}`` is put where a list's last value ends
    and the next object starts, and before the list's own end, and the result is used only if it parses. A stray quote
    before a list's next object (``},"{"label"``) is dropped in the same repair: album run 18 lost a song's right
    chords to it.

    If that still does not parse, two larger repairs are tried, smallest first, and the first result that parses is
    used: a list closed twice where an object ends (``["D"]]]}``) is closed once, and then the escaped quotes of objects
    written as strings (``"{\\"label\\": ..``) are unescaped as well. Album run 19 lost all three of a song's chords to
    these two. Trying the smallest repair first keeps a quote a line escapes on purpose (``he said \\"go\\"``) when the
    text needed only closing."""

    STRAY_QUOTE: ClassVar[re.Pattern[str]] = re.compile(',\\s*"\\s*\\{')
    UNCLOSED: ClassVar[re.Pattern[str]] = re.compile("\\]\\s*,\\s*\\{")
    UNCLOSED_LAST: ClassVar[re.Pattern[str]] = re.compile("\\]\\s*\\]\\s*\\}$")
    CLOSED_TWICE: ClassVar[re.Pattern[str]] = re.compile("\\]\\]\\]\\s*\\}")

    def __init__(self, loads: Callable[[str], Any] | None = None) -> None:
        """Parse with `loads`, which defaults to the standard library's, keeping repeated keys."""
        self._loads = loads or (lambda text: json.loads(text, object_pairs_hook=self._pairs))

    def read(self, text: str) -> dict[str, Any]:
        """The object between the first ``{`` and the last ``}``. Raise ValueError when there is none."""
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise ValueError("no JSON object was found")
        found = text[start : end + 1]
        try:
            data = self._spliced(self._loads(found))
        except json.JSONDecodeError as error:
            data = self._repaired(found, error)
        except RecursionError as error:
            raise ValueError("the JSON is not valid (nested too deeply)") from error
        return dict(data)  # text that starts with "{" and parses is always an object

    def _repaired(self, found: str, error: json.JSONDecodeError) -> Any:
        """The first of the repairs, smallest first, that parses; raise ValueError naming `error` when none does."""
        unquoted = self.STRAY_QUOTE.sub(",{", found)
        closed = self.UNCLOSED_LAST.sub("]}]}", self.UNCLOSED.sub("]},{", unquoted))
        once = self.CLOSED_TWICE.sub("]]}", closed)
        for repair in (closed, once, once.replace('\\"', '"')):
            try:
                return self._spliced(self._loads(repair))
            except json.JSONDecodeError:
                continue
        raise ValueError(f"the JSON is not valid ({error})") from error

    @staticmethod
    def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any] | tuple[dict[str, Any], ...]:
        """An object, or, when a key repeats, the objects it runs together as a tuple (JSON never makes one)."""
        groups: list[dict[str, Any]] = [{}]
        for key, value in pairs:
            if key in groups[-1]:
                groups.append({})
            groups[-1][key] = value
        return groups[0] if len(groups) == 1 else tuple(groups)

    @classmethod
    def _spliced(cls, value: Any) -> Any:
        """The value with each run of objects split into its objects inside a list, and merged, last key winning,
        anywhere else."""
        if isinstance(value, tuple):
            merged: dict[str, Any] = {}
            for group in value:
                merged.update(group)
            return cls._spliced(merged)
        if isinstance(value, list):
            items: list[Any] = []
            for item in value:
                if isinstance(item, tuple):
                    items.extend(cls._spliced(group) for group in item)
                else:
                    items.append(cls._spliced(item))
            return items
        if isinstance(value, dict):
            return {key: cls._spliced(item) for key, item in value.items()}
        return value
