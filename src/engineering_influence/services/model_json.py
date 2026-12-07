# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Reads the JSON object out of a model's answer."""

import json
import re
from typing import Any, ClassVar

from engineering_influence.services.interfaces.model_json_interface import ModelJsonInterface


class ModelJson(ModelJsonInterface):
    """A model often wraps its JSON in a code fence or a sentence. The object is what sits between the first brace and
    the last, inside the first fence when there is one."""

    FENCE: ClassVar[re.Pattern[str]] = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)

    def load(self, text: str) -> dict[str, Any]:
        """The JSON object in the answer. Raise ValueError saying what is wrong when there is none."""
        fenced = self.FENCE.search(text)
        body = fenced.group(1) if fenced else text
        start, end = body.find("{"), body.rfind("}")
        if start < 0 or end < start:
            raise ValueError("the answer holds no JSON object")
        try:
            data: dict[str, Any] = json.loads(body[start : end + 1])
        except json.JSONDecodeError as error:
            raise ValueError(
                f"the JSON does not parse: {error.msg} at line {error.lineno}"
            ) from error
        return data
