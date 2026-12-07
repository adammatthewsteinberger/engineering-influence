# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for VoiceCaster."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from engineering_influence.models.music.attestation import Attestation
    from engineering_influence.models.music.casting_need import CastingNeed
    from engineering_influence.models.music.voice import Voice
    from engineering_influence.models.music.voice_request import VoiceRequest
    from engineering_influence.models.music.voicebank import Voicebank


class VoiceCasterInterface(ABC):
    """Chooses a voice for each song."""

    __slots__ = ()

    @abstractmethod
    def cast(
        self,
        banks: Sequence[Voicebank],
        attestations: Sequence[Attestation],
        need: CastingNeed,
        requests: Sequence[VoiceRequest],
    ) -> tuple[Voice, ...]:
        """One voice per request. Raise VOICEBANK_LICENSE_UNVERIFIED or NO_ELIGIBLE_VOICE when none may sing."""
