from collections.abc import Callable

import pytest

from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.models.music.voicebank import Voicebank


@pytest.fixture
def make_bank() -> Callable[..., Voicebank]:
    """A voicebank that is free, commercial-safe and open on every content question, with changes applied."""

    def make(**changes: object) -> Voicebank:
        values: dict[str, object] = {
            "id": "lem_ds25",
            "name": "Lem",
            "version": "2.5",
            "developer": "wik_wav",
            "homepage_url": "https://bank.example",
            "terms_url": "https://bank.example/terms",
            "terms_retrieved": "2026-12-06",
            "terms_sha256": "",
            "commercial": "free",
            "vocoder": "OpenVPI",
            "vocoder_output_commercial": "yes",
            "credit": "Vocal: Lem",
            "religious": "allowed",
            "political": "allowed",
            "explicit": "allowed",
            "range": VoiceProfile(
                VoicePart.BARITONE,
                Pitch.parse("G2"),
                Pitch.parse("E4"),
                Pitch.parse("A2"),
                Pitch.parse("D4"),
            ),
            "range_measured": False,
            "styles": ("warm",),
            "modes": ("civet", "quoll"),
            "checkpoints": (),
            "evidence": ("https://bank.example",),
        }
        values.update(changes)
        return Voicebank(**values)  # type: ignore[arg-type]

    return make
