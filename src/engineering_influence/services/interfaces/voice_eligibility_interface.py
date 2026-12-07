# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Interface for VoiceEligibility."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from engineering_influence.models.music.attestation import Attestation
    from engineering_influence.models.music.casting_need import CastingNeed
    from engineering_influence.models.music.eligibility import Eligibility
    from engineering_influence.models.music.voicebank import Voicebank


class VoiceEligibilityInterface(ABC):
    """Says whether a voicebank may sing an album."""

    __slots__ = ()

    @abstractmethod
    def check(
        self, bank: Voicebank, attestations: Sequence[Attestation], need: CastingNeed
    ) -> Eligibility:
        """Whether the bank may sing an album with this need, and what stands in the way."""
