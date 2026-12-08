# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Applies the licence and content rules of ADR 0022 to one voicebank."""

from collections.abc import Sequence

from engineering_influence.models.music.attestation import Attestation
from engineering_influence.models.music.casting_need import CastingNeed
from engineering_influence.models.music.eligibility import Eligibility
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.services.interfaces.voice_eligibility_interface import (
    VoiceEligibilityInterface,
)


class VoiceEligibility(VoiceEligibilityInterface):
    """It fails closed: a fact the catalog marks ``unstated`` is never read as allowed.

    Always: a religious album excludes a bank whose terms are ``no_proselytizing``, ``banned`` or ``unstated`` on
    religion; a political album needs ``allowed`` on politics; an explicit one needs ``allowed`` on explicit content.

    For a release: ``forbidden`` and a vocoder whose output is ``no`` block for good. A ``paid_license`` or
    ``permission`` bank needs a ``license`` attestation, every bank needs a ``terms_review`` attestation whose hash is
    the catalog's (so a changed terms page needs a new review), and an ``unstated`` vocoder needs a ``vocoder``
    attestation. Those three are ``unverified``: a person can lift them."""

    def check(
        self, bank: Voicebank, attestations: Sequence[Attestation], need: CastingNeed
    ) -> Eligibility:
        """Whether ``bank`` may sing an album with this need, given what people have attested."""
        blocked: list[str] = []
        unverified: list[str] = []
        if need.religious and bank.religious != "allowed":
            blocked.append(f"its terms on religious songs are {bank.religious}")
        if need.political and bank.political != "allowed":
            blocked.append(f"its terms on political songs are {bank.political}")
        if need.explicit and bank.explicit != "allowed":
            blocked.append(f"its terms on explicit songs are {bank.explicit}")
        if need.release:
            if bank.commercial == "forbidden":
                blocked.append("its terms forbid commercial use")
            if bank.vocoder_output_commercial == "no":
                blocked.append("its vocoder's output may not be used commercially")
            # An attestation made before the terms were last retrieved read an older page.
            mine = [
                a for a in attestations if a.bank_id == bank.id and a.on >= bank.terms_retrieved
            ]
            if bank.commercial in ("paid_license", "permission") and not any(
                a.kind == "license" for a in mine
            ):
                unverified.append(
                    f"a {bank.commercial} is needed: ei voices attest {bank.id} license"
                )
            if not any(
                a.kind == "terms_review" and a.terms_sha256 == bank.terms_sha256 for a in mine
            ):
                unverified.append(
                    f"its terms ({bank.terms_url}) are not reviewed: ei voices attest {bank.id} terms_review"
                )
            if bank.vocoder_output_commercial == "unstated" and not any(
                a.kind == "vocoder" for a in mine
            ):
                unverified.append(
                    f"its vocoder ({bank.vocoder}) does not say its output is free to use commercially: "
                    f"ei voices attest {bank.id} vocoder"
                )
        return Eligibility(tuple(blocked), tuple(unverified))
