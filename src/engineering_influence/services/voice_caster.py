# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Chooses a voice for each song, from the voices an album is allowed to use."""

from collections.abc import Sequence

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.attestation import Attestation
from engineering_influence.models.music.casting_need import CastingNeed
from engineering_influence.models.music.voice import Voice
from engineering_influence.models.music.voice_request import VoiceRequest
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.services.interfaces.voice_caster_interface import VoiceCasterInterface
from engineering_influence.services.interfaces.voice_eligibility_interface import (
    VoiceEligibilityInterface,
)


class VoiceCaster(VoiceCasterInterface):
    """Casting is deterministic. Banks are taken in id order and a bank's voices in mode order. The lead voice is the
    one that fits the most requests (the first on a tie), and a song gets the lead when it fits, else the first voice
    that fits, else the lead, so one voice sings the album unless a request calls for another. When no bank may sing,
    ``VOICEBANK_LICENSE_UNVERIFIED`` says what a person can attest and ``NO_ELIGIBLE_VOICE`` says what the terms rule out."""

    def __init__(self, eligibility: VoiceEligibilityInterface) -> None:
        """Use the eligibility rules."""
        self._eligibility = eligibility

    def cast(
        self,
        banks: Sequence[Voicebank],
        attestations: Sequence[Attestation],
        need: CastingNeed,
        requests: Sequence[VoiceRequest],
    ) -> tuple[Voice, ...]:
        """One voice per request, in order."""
        allowed: list[tuple[Voice, Voicebank]] = []
        blocked: list[str] = []
        pending: list[str] = []
        for bank in sorted(banks, key=lambda b: b.id):
            verdict = self._eligibility.check(bank, attestations, need)
            if verdict.eligible:
                allowed += [(voice, bank) for voice in bank.voices()]
            elif verdict.blocked:
                blocked += [f"{bank.id}: {reason}" for reason in verdict.blocked]
            else:
                pending += [f"{bank.id}: {reason}" for reason in verdict.unverified]
        if not allowed:
            raise self._none(blocked, pending)
        lead = max(
            allowed,
            key=lambda pair: (sum(self._fits(pair[1], r) for r in requests), -allowed.index(pair)),
        )
        cast: list[Voice] = []
        for request in requests:
            fitting = [pair for pair in allowed if self._fits(pair[1], request)]
            cast.append(lead[0] if self._fits(lead[1], request) or not fitting else fitting[0][0])
        return tuple(cast)

    @staticmethod
    def _fits(bank: Voicebank, request: VoiceRequest) -> bool:
        return (request.part is None or bank.range.part is request.part) and (
            request.style is None or request.style in bank.styles
        )

    @staticmethod
    def _none(blocked: list[str], pending: list[str]) -> ApplicationError:
        if pending:
            return ApplicationError(
                code="VOICEBANK_LICENSE_UNVERIFIED",
                message="no voice can sing this album until a person records what is unverified: "
                + "; ".join(pending),
                http_status=422,
            )
        reasons = "; ".join(blocked) or "no voicebank is installed"
        return ApplicationError(
            code="NO_ELIGIBLE_VOICE",
            message=f"no voice may sing this album: {reasons}",
            http_status=422,
        )
