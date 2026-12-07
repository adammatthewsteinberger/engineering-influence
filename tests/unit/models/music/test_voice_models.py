from collections.abc import Callable

import pytest

from engineering_influence.models.music.attestation import Attestation
from engineering_influence.models.music.casting_need import CastingNeed
from engineering_influence.models.music.eligibility import Eligibility
from engineering_influence.models.music.voice import Voice
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voice_request import VoiceRequest
from engineering_influence.models.music.voicebank import Voicebank

HASH = "a" * 64


def test_a_voice_is_a_bank_and_a_mode() -> None:
    assert Voice("lem_ds25", "civet").id == "lem_ds25:civet"


@pytest.mark.parametrize("bank, mode", [("", "civet"), ("lem", " "), (1, "civet")])
def test_a_voice_needs_a_bank_and_a_mode(bank: object, mode: object) -> None:
    with pytest.raises(ValueError, match="bank id and a mode"):
        Voice(bank, mode)  # type: ignore[arg-type]


def test_a_bank_has_a_voice_for_each_mode(make_bank: Callable[..., Voicebank]) -> None:
    assert [v.id for v in make_bank().voices()] == ["lem_ds25:civet", "lem_ds25:quoll"]


@pytest.mark.parametrize("terms", ["", HASH])
def test_an_attestation_is_recorded(terms: str) -> None:
    assert Attestation("lem_ds25", "terms_review", terms, "Ada", "2026-12-06").by == "Ada"


@pytest.mark.parametrize(
    "bank, kind, terms, by, on",
    [
        ("Lem", "license", "", "Ada", "2026-12-06"),
        (3, "license", "", "Ada", "2026-12-06"),
        ("lem", "trust", "", "Ada", "2026-12-06"),
        ("lem", "license", "abc", "Ada", "2026-12-06"),
        ("lem", "license", 5, "Ada", "2026-12-06"),
        ("lem", "license", "", " ", "2026-12-06"),
        ("lem", "license", "", 7, "2026-12-06"),
        ("lem", "license", "", "Ada\nby", "2026-12-06"),
    ],
)
def test_a_bad_attestation_is_refused(
    bank: object, kind: str, terms: object, by: object, on: str
) -> None:
    with pytest.raises(ValueError, match="an attestation names"):
        Attestation(bank, kind, terms, by, on)  # type: ignore[arg-type]


@pytest.mark.parametrize("on", ["yesterday", "2026-13-01", 20261206])
def test_an_attestation_needs_a_real_date(on: object) -> None:
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        Attestation("lem", "license", "", "Ada", on)  # type: ignore[arg-type]


def test_a_casting_need_defaults_to_no_content_flags() -> None:
    need = CastingNeed(release=True)
    assert (need.religious, need.political, need.explicit) == (False, False, False)


@pytest.mark.parametrize("field", ["release", "religious", "political", "explicit"])
def test_a_casting_need_flag_must_be_a_bool(field: str) -> None:
    flags: dict[str, object] = {"release": True, field: 1}
    with pytest.raises(ValueError, match="True or False"):
        CastingNeed(**flags)  # type: ignore[arg-type]


def test_a_voice_request_may_leave_everything_open() -> None:
    assert VoiceRequest() == VoiceRequest(None, None)
    assert VoiceRequest(VoicePart.TENOR, "warm").style == "warm"


@pytest.mark.parametrize("part, style", [("tenor", None), (None, " "), (None, 3)])
def test_a_bad_voice_request_is_refused(part: object, style: object) -> None:
    with pytest.raises(ValueError, match="VoicePart"):
        VoiceRequest(part, style)  # type: ignore[arg-type]


def test_an_eligibility_with_no_reasons_is_eligible() -> None:
    assert Eligibility().eligible
    assert not Eligibility(blocked=("x",)).eligible
    assert not Eligibility(unverified=("x",)).eligible


def test_eligibility_reasons_are_text() -> None:
    with pytest.raises(ValueError, match="reasons are text"):
        Eligibility(blocked=(1,))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "change, message",
    [
        ({"id": "Lem"}, "id is lower case"),
        ({"id": 3}, "id is lower case"),
        ({"name": " "}, "id is lower case"),
        ({"homepage_url": "ftp://x"}, "http"),
        ({"terms_url": "bank.example"}, "http"),
        ({"evidence": ()}, "http"),
        ({"evidence": ("nope",)}, "http"),
        ({"terms_retrieved": "soon"}, "YYYY-MM-DD"),
        ({"terms_retrieved": 5}, "YYYY-MM-DD"),
        ({"terms_sha256": "abc"}, "64 hex"),
        ({"terms_sha256": 5}, "64 hex"),
        ({"commercial": "gratis"}, "commercial is one of"),
        ({"vocoder_output_commercial": "maybe"}, "vocoder_output_commercial"),
        ({"religious": "sometimes"}, "religious is one of"),
        ({"political": "no_proselytizing"}, "political is one of"),
        ({"explicit": "x"}, "explicit is one of"),
        ({"credit": 5}, "credit is text"),
        ({"range": "G2"}, "range is a VoiceProfile"),
        ({"range_measured": 1}, "range_measured"),
        ({"styles": ()}, "styles is"),
        ({"styles": ("a", "a")}, "styles is"),
        ({"styles": (["a"],)}, "styles is"),
        ({"styles": (" ",)}, "styles is"),
        ({"modes": ()}, "modes is"),
        ({"modes": ["civet"]}, "modes is"),
        ({"modes": ("Civet",)}, "modes are lower case"),
        ({"checkpoints": (("a.ckpt", "abc"),)}, "checkpoint"),
        ({"checkpoints": (("a.ckpt",),)}, "checkpoint"),
        ({"checkpoints": (["a.ckpt", HASH],)}, "checkpoint"),
        ({"checkpoints": ((" ", HASH),)}, "checkpoint"),
        ({"checkpoints": ((1, HASH),)}, "checkpoint"),
        ({"checkpoints": (("a.ckpt", 1),)}, "checkpoint"),
    ],
)
def test_an_unusable_voicebank_is_refused(
    make_bank: Callable[..., Voicebank], change: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        make_bank(**change)


def test_a_voicebank_may_pin_checkpoints_and_a_terms_hash(
    make_bank: Callable[..., Voicebank],
) -> None:
    bank = make_bank(checkpoints=(("model.ckpt", HASH),), terms_sha256=HASH)
    assert bank.checkpoints == (("model.ckpt", HASH),)


def test_the_refusal_names_the_bank(make_bank: Callable[..., Voicebank]) -> None:
    with pytest.raises(ValueError, match="voicebank 'lem_ds25'"):
        make_bank(commercial="x")
