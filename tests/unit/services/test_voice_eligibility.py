from collections.abc import Callable

import pytest

from engineering_influence.models.music.attestation import Attestation
from engineering_influence.models.music.casting_need import CastingNeed
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.services.voice_eligibility import VoiceEligibility

eligibility = VoiceEligibility()
RELEASE = CastingNeed(release=True)
HASH = "c" * 64


def attest(kind: str, bank: str = "lem_ds25", terms: str = "") -> Attestation:
    return Attestation(bank, kind, terms, "Ada", "2026-12-06")


def test_a_free_bank_needs_only_a_terms_review_for_release(
    make_bank: Callable[..., Voicebank],
) -> None:
    found = eligibility.check(make_bank(), [], RELEASE)
    assert not found.eligible
    assert found.blocked == ()
    assert len(found.unverified) == 1
    assert "ei voices attest lem_ds25 terms_review" in found.unverified[0]
    assert eligibility.check(make_bank(), [attest("terms_review")], RELEASE).eligible


def test_a_review_made_before_the_terms_were_retrieved_is_stale(
    make_bank: Callable[..., Voicebank],
) -> None:
    old = Attestation("lem_ds25", "terms_review", "", "Ada", "2020-01-01")
    assert not eligibility.check(make_bank(), [old], RELEASE).eligible


def test_a_changed_terms_page_needs_a_new_review(make_bank: Callable[..., Voicebank]) -> None:
    old = [attest("terms_review", terms="")]
    assert not eligibility.check(make_bank(terms_sha256=HASH), old, RELEASE).eligible
    assert eligibility.check(
        make_bank(terms_sha256=HASH), [attest("terms_review", terms=HASH)], RELEASE
    ).eligible


def test_an_attestation_for_another_bank_does_not_count(
    make_bank: Callable[..., Voicebank],
) -> None:
    assert not eligibility.check(
        make_bank(), [attest("terms_review", bank="other")], RELEASE
    ).eligible


@pytest.mark.parametrize("status", ["paid_license", "permission"])
def test_a_paid_bank_needs_a_licence(make_bank: Callable[..., Voicebank], status: str) -> None:
    bank = make_bank(commercial=status)
    review = attest("terms_review")
    found = eligibility.check(bank, [review], RELEASE)
    assert f"a {status} is needed" in found.unverified[0]
    assert eligibility.check(bank, [review, attest("license")], RELEASE).eligible


def test_a_vocoder_that_does_not_say_needs_a_sign_off(make_bank: Callable[..., Voicebank]) -> None:
    bank = make_bank(vocoder_output_commercial="unstated")
    review = attest("terms_review")
    found = eligibility.check(bank, [review], RELEASE)
    assert "ei voices attest lem_ds25 vocoder" in found.unverified[0]
    assert eligibility.check(bank, [review, attest("vocoder")], RELEASE).eligible


def test_forbidden_commercial_use_and_a_closed_vocoder_block_for_good(
    make_bank: Callable[..., Voicebank],
) -> None:
    everything = [attest("terms_review"), attest("license"), attest("vocoder")]
    found = eligibility.check(
        make_bank(commercial="forbidden", vocoder_output_commercial="no"), everything, RELEASE
    )
    assert found.blocked == (
        "its terms forbid commercial use",
        "its vocoder's output may not be used commercially",
    )


def test_a_draft_needs_no_commercial_rights(make_bank: Callable[..., Voicebank]) -> None:
    draft = CastingNeed(release=False)
    bank = make_bank(commercial="forbidden", vocoder_output_commercial="unstated")
    assert eligibility.check(bank, [], draft).eligible


@pytest.mark.parametrize(
    "need, field, value, phrase",
    [
        ("religious", "religious", "no_proselytizing", "religious songs are no_proselytizing"),
        ("religious", "religious", "banned", "religious songs are banned"),
        ("religious", "religious", "unstated", "religious songs are unstated"),
        ("political", "political", "banned", "political songs are banned"),
        ("political", "political", "unstated", "political songs are unstated"),
        ("explicit", "explicit", "banned", "explicit songs are banned"),
        ("explicit", "explicit", "unstated", "explicit songs are unstated"),
    ],
)
def test_content_the_terms_do_not_allow_blocks_even_a_draft(
    make_bank: Callable[..., Voicebank], need: str, field: str, value: str, phrase: str
) -> None:
    content: dict[str, object] = {need: True}
    found = eligibility.check(
        make_bank(**{field: value}), [], CastingNeed(release=False, **content)
    )  # type: ignore[arg-type]
    assert found.blocked == (f"its terms on {phrase}",)


def test_allowed_content_does_not_block(make_bank: Callable[..., Voicebank]) -> None:
    need = CastingNeed(release=False, religious=True, political=True, explicit=True)
    assert eligibility.check(make_bank(), [], need).eligible
