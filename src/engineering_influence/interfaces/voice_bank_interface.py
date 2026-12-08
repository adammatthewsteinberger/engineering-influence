# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Port: where voicebank records and attestations live."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering_influence.models.music.attestation import Attestation
    from engineering_influence.models.music.voicebank import Voicebank


class VoiceBankInterface(ABC):
    """The registry of voicebanks that ship with the package and any the user adds, and the user's attestations."""

    __slots__ = ()

    @abstractmethod
    def banks(self) -> tuple[Voicebank, ...]:
        """Every voicebank, sorted by id."""

    @abstractmethod
    def attestations(self) -> tuple[Attestation, ...]:
        """Every attestation recorded so far."""

    @abstractmethod
    def attest(self, attestation: Attestation) -> None:
        """Record an attestation."""
