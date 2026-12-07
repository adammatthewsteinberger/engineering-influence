# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Reads the JSON object out of a model's answer."""

import json
import re
from typing import Any, ClassVar

from engineering_influence.services.interfaces.model_json_interface import ModelJsonInterface


class ModelJson(ModelJsonInterface):
    """A model often wraps its JSON in a code fence or a sentence. The object is the first one that parses, tried at
    every opening brace, inside each code fence before the whole text."""

    FENCE: ClassVar[re.Pattern[str]] = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)

    def load(self, text: str) -> dict[str, Any]:
        """The first JSON object in the answer, looking inside code fences first. Raise ValueError when there is none."""
        decoder = json.JSONDecoder()
        bodies = [fenced.group(1) for fenced in self.FENCE.finditer(text)] + [text]
        for body in bodies:
            for brace in re.finditer(r"\{", body):
                try:
                    value, _ = decoder.raw_decode(body, brace.start())
                except json.JSONDecodeError:
                    continue
                return dict(value)  # a value that starts at "{" is always an object
        raise ValueError("the answer holds no JSON object that parses")
