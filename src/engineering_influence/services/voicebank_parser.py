# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Reads one voicebank out of a TOML table."""

from collections.abc import Mapping
from typing import Any, ClassVar

from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.services.interfaces.voicebank_parser_interface import (
    VoicebankParserInterface,
)


class VoicebankParser(VoicebankParserInterface):
    """Every field of ``Voicebank`` is a key, except that ``range`` is written as ``part``, ``hard_low``, ``hard_high``,
    ``safe_low`` and ``safe_high`` (pitch names such as ``G2``), and each checkpoint is a ``[file, sha256]`` pair."""

    KEYS: ClassVar[tuple[str, ...]] = (
        "id", "name", "version", "developer", "homepage_url", "terms_url", "terms_retrieved",
        "terms_sha256", "commercial", "vocoder", "vocoder_output_commercial", "credit", "religious",
        "political", "explicit", "part", "hard_low", "hard_high", "safe_low", "safe_high",
        "range_measured", "styles", "modes", "checkpoints", "evidence",
    )  # fmt: skip
    RANGE: ClassVar[tuple[str, ...]] = ("part", "hard_low", "hard_high", "safe_low", "safe_high")
    LISTS: ClassVar[tuple[str, ...]] = ("styles", "modes", "checkpoints", "evidence")

    def parse(self, data: Mapping[str, Any]) -> Voicebank:
        """The voicebank in the table. Raise ValueError when a key is missing or a value is not usable."""
        missing = [key for key in self.KEYS if key not in data]
        if missing:
            raise ValueError(f"missing key(s): {', '.join(missing)}")
        unknown = sorted(set(data) - set(self.KEYS))
        if unknown:
            raise ValueError(f"unknown key(s): {', '.join(unknown)}")
        values = {key: value for key, value in data.items() if key not in self.RANGE}
        bad = [key for key in self.LISTS if not isinstance(values[key], list)]
        if bad:
            raise ValueError(f"{', '.join(bad)} must be a list")
        values.update({key: tuple(values[key]) for key in self.LISTS})
        if any(not isinstance(c, list) for c in values["checkpoints"]):
            raise ValueError("each checkpoint is a [file, sha256] pair")
        values["checkpoints"] = tuple(tuple(c) for c in values["checkpoints"])
        values["range"] = VoiceProfile(
            VoicePart(data["part"]),
            Pitch.parse(data["hard_low"]),
            Pitch.parse(data["hard_high"]),
            Pitch.parse(data["safe_low"]),
            Pitch.parse(data["safe_high"]),
        )
        return Voicebank(**values)
