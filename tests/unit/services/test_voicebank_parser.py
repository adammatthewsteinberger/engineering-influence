import tomllib
from typing import Any

import pytest

from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.services.voicebank_parser import VoicebankParser

TEXT = """
id = "lem_ds25"
name = "Lem"
version = "2.5"
developer = "wik_wav"
homepage_url = "https://bank.example"
terms_url = "https://bank.example/terms"
terms_retrieved = "2026-12-06"
terms_sha256 = ""
commercial = "free"
vocoder = "OpenVPI"
vocoder_output_commercial = "yes"
credit = "Vocal: Lem"
religious = "allowed"
political = "allowed"
explicit = "allowed"
part = "baritone"
hard_low = "G2"
hard_high = "E4"
safe_low = "A2"
safe_high = "D4"
range_measured = false
styles = ["warm"]
modes = ["civet"]
checkpoints = [["model.ckpt", "%s"]]
evidence = ["https://bank.example"]
""" % ("b" * 64)
parser = VoicebankParser()


def table(**changes: object) -> dict[str, Any]:
    data = tomllib.loads(TEXT)
    data.update(changes)
    return data


def test_a_table_becomes_a_voicebank() -> None:
    bank = parser.parse(table())
    assert bank.range.part is VoicePart.BARITONE
    assert bank.range.hard_low.name == "G2"
    assert bank.checkpoints == (("model.ckpt", "b" * 64),)
    assert bank.modes == ("civet",)


def test_missing_and_unknown_keys_are_named() -> None:
    data = table()
    del data["credit"]
    with pytest.raises(ValueError, match="missing key.*credit"):
        parser.parse(data)
    with pytest.raises(ValueError, match="unknown key.*loudness"):
        parser.parse(table(loudness=1))


def test_a_list_field_must_be_a_list() -> None:
    with pytest.raises(ValueError, match="styles, modes must be a list"):
        parser.parse(table(styles="warm", modes="civet"))


def test_a_checkpoint_is_a_pair() -> None:
    with pytest.raises(ValueError, match="pair"):
        parser.parse(table(checkpoints=["model.ckpt"]))


@pytest.mark.parametrize("change", [{"part": "diva"}, {"hard_low": "H9"}])
def test_a_range_that_is_not_usable_is_refused(change: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        parser.parse(table(**change))


def test_a_value_the_model_refuses_is_refused() -> None:
    with pytest.raises(ValueError, match="commercial is one of"):
        parser.parse(table(commercial="gratis"))
