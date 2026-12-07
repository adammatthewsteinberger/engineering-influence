from collections.abc import Callable

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.models.music.attestation import Attestation
from engineering_influence.models.music.casting_need import CastingNeed
from engineering_influence.models.music.pitch import Pitch
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.models.music.voice_request import VoiceRequest
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.services.voice_caster import VoiceCaster
from engineering_influence.services.voice_eligibility import VoiceEligibility

caster = VoiceCaster(VoiceEligibility())
RELEASE = CastingNeed(release=True)
MEZZO = VoiceProfile(
    VoicePart.MEZZO, Pitch.parse("F3"), Pitch.parse("A5"), Pitch.parse("A3"), Pitch.parse("F5")
)


def reviewed(*ids: str) -> list[Attestation]:
    return [Attestation(i, "terms_review", "", "Ada", "2026-12-06") for i in ids]


@pytest.fixture
def banks(make_bank: Callable[..., Voicebank]) -> list[Voicebank]:
    return [
        make_bank(id="b_mezzo", range=MEZZO, styles=("warm", "bright"), modes=("b1",)),
        make_bank(id="a_baritone", styles=("warm",), modes=("a1", "a2")),
    ]


def ids(voices: tuple[object, ...]) -> list[str]:
    return [v.id for v in voices]  # type: ignore[attr-defined]


def test_one_voice_sings_the_album_when_nothing_asks_otherwise(banks: list[Voicebank]) -> None:
    cast = caster.cast(banks, reviewed("a_baritone", "b_mezzo"), RELEASE, [VoiceRequest()] * 3)
    assert ids(cast) == ["a_baritone:a1"] * 3


def test_the_lead_is_the_voice_that_fits_the_most_songs(banks: list[Voicebank]) -> None:
    requests = [
        VoiceRequest(VoicePart.MEZZO),
        VoiceRequest(VoicePart.MEZZO),
        VoiceRequest(VoicePart.BARITONE),
    ]
    cast = caster.cast(banks, reviewed("a_baritone", "b_mezzo"), RELEASE, requests)
    assert ids(cast) == ["b_mezzo:b1", "b_mezzo:b1", "a_baritone:a1"]


def test_a_style_can_pick_the_voice(banks: list[Voicebank]) -> None:
    cast = caster.cast(
        banks, reviewed("a_baritone", "b_mezzo"), RELEASE, [VoiceRequest(style="bright")]
    )
    assert ids(cast) == ["b_mezzo:b1"]


def test_a_request_nothing_fits_gets_the_lead(banks: list[Voicebank]) -> None:
    cast = caster.cast(
        banks, reviewed("a_baritone", "b_mezzo"), RELEASE, [VoiceRequest(VoicePart.SOPRANO)]
    )
    assert ids(cast) == ["a_baritone:a1"]


def test_no_requests_cast_no_songs_but_still_need_a_voice(banks: list[Voicebank]) -> None:
    assert caster.cast(banks, reviewed("a_baritone"), RELEASE, []) == ()
    with pytest.raises(ApplicationError):
        caster.cast(banks, [], RELEASE, [])


def test_a_bank_nobody_has_reviewed_is_left_out(banks: list[Voicebank]) -> None:
    cast = caster.cast(banks, reviewed("b_mezzo"), RELEASE, [VoiceRequest(VoicePart.BARITONE)])
    assert ids(cast) == ["b_mezzo:b1"]


def test_when_only_attestations_are_missing_the_error_says_what_to_attest(
    banks: list[Voicebank],
) -> None:
    with pytest.raises(ApplicationError) as caught:
        caster.cast(banks, [], RELEASE, [VoiceRequest()])
    assert caught.value.code == "VOICEBANK_LICENSE_UNVERIFIED"
    assert caught.value.http_status == 422
    assert "a_baritone: its terms" in caught.value.message
    assert "ei voices attest b_mezzo terms_review" in caught.value.message


def test_when_the_terms_rule_everything_out_the_error_says_why(
    make_bank: Callable[..., Voicebank],
) -> None:
    banks = [make_bank(religious="banned")]
    with pytest.raises(ApplicationError) as caught:
        caster.cast(
            banks, reviewed("lem_ds25"), CastingNeed(release=True, religious=True), [VoiceRequest()]
        )
    assert caught.value.code == "NO_ELIGIBLE_VOICE"
    assert "lem_ds25: its terms on religious songs are banned" in caught.value.message


def test_no_banks_is_no_eligible_voice() -> None:
    with pytest.raises(ApplicationError) as caught:
        caster.cast([], [], RELEASE, [VoiceRequest()])
    assert caught.value.code == "NO_ELIGIBLE_VOICE"
    assert "no voicebank is installed" in caught.value.message


def test_a_blocked_bank_does_not_hide_an_unverified_one(
    make_bank: Callable[..., Voicebank],
) -> None:
    banks = [make_bank(id="a_closed", commercial="forbidden"), make_bank(id="b_open")]
    with pytest.raises(ApplicationError) as caught:
        caster.cast(banks, [], RELEASE, [VoiceRequest()])
    assert caught.value.code == "VOICEBANK_LICENSE_UNVERIFIED"
