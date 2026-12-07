"""The recipe for training a voice: documented commands, honest about what is missing, and a catalog entry that fails closed."""

import tomllib

import pytest

from engineering_influence.infrastructure.voice_bank.toml_training_corpora import (
    TomlTrainingCorpora,
)
from engineering_influence.models.music.attestation import Attestation
from engineering_influence.models.music.casting_need import CastingNeed
from engineering_influence.models.music.training_corpus import TrainingCorpus
from engineering_influence.services.voice_eligibility import VoiceEligibility
from engineering_influence.services.voice_training_recipe import VoiceTrainingRecipe
from engineering_influence.services.voicebank_parser import VoicebankParser

CORPORA = {c.id: c for c in TomlTrainingCorpora().corpora()}


def recipe(corpus: str = "lem_singing", part: str = "tenor", by: str = "Ada") -> tuple[str, ...]:
    return VoiceTrainingRecipe().recipe(CORPORA[corpus], "my_voice", part, by, "2026-12-07")


def entry(lines: tuple[str, ...]) -> dict[str, object]:
    return tomllib.loads("\n".join(lines[lines.index("[[voicebank]]") :]))["voicebank"][0]


def test_the_steps_are_the_documented_commands_and_say_what_the_documentation_leaves_out() -> None:
    text = "\n".join(recipe())
    assert "python scripts/binarize.py --config my_config.yaml" in text
    assert "python scripts/train.py --config my_config.yaml --exp_name my_voice --reset" in text
    assert "checkpoints/my_voice_variance" in text and "does not name the variance config" in text
    assert "where an ONNX export lands" in text
    assert "hf download wik-wav/lem-singing-corpus" in text and "CC BY 4.0" in text
    assert "Nothing here trains, downloads or changes anything" in text


def test_the_catalog_entry_is_readable_by_the_registry_and_may_not_sing_a_release_until_attested() -> (
    None
):
    bank = VoicebankParser().parse(entry(recipe()))
    assert (bank.id, bank.commercial, bank.credit, bank.range.part.value) == (
        "my_voice", "permission", "wik_wav", "tenor",
    )  # fmt: skip
    check = VoiceEligibility()
    need = CastingNeed(release=True)
    assert not check.check(bank, (), need).eligible
    done = [
        Attestation("my_voice", kind, "", "Ada", "2026-12-07")
        for kind in ("terms_review", "vocoder", "license")
    ]
    for left_out in done:  # each of the three is needed
        some = tuple(a for a in done if a is not left_out)
        assert not check.check(bank, some, need).eligible
    assert check.check(bank, tuple(done), need).eligible


def test_a_voice_of_your_own_gets_a_placeholder_link_and_your_name_in_the_credit() -> None:
    lines = recipe("own", "baritone")
    assert "A corpus of your own." in lines
    made = entry(lines)
    assert (
        made["homepage_url"] == VoiceTrainingRecipe.PLACEHOLDER and made["credit"] == "Vocal: Ada"
    )
    assert (
        made["commercial"] == "permission"
    )  # your own rights, or a singer's consent, are attested


def test_the_lem_entry_points_at_its_terms_page_as_well_as_the_corpus_page() -> None:
    made = entry(recipe())
    assert made["terms_url"] == "https://wik-wav.neocities.org/lem-voicebank-tos"
    assert made["evidence"] == [
        "https://wik-wav.neocities.org/lem-utau-voicebank",
        "https://wik-wav.neocities.org/lem-voicebank-tos",
    ]


def test_the_steps_do_not_point_at_a_command_that_cannot_sing_and_name_the_variance_columns() -> (
    None
):
    text = "\n".join(recipe())
    assert "`--no-release` stops at the sheet music" in text
    assert "ph_num" in text and "note_seq" in text and "does not check them yet" in text


def test_a_corpus_that_does_not_allow_a_release_makes_a_forbidden_voice() -> None:
    corpus = TrainingCorpus(
        "closed",
        "Closed",
        "https://c.example",
        "",
        (),
        "CC BY-NC 4.0",
        False,
        "Someone",
        ("en",),
        0,
        "2026-12-07",
        (),
    )
    lines = VoiceTrainingRecipe().recipe(corpus, "my_voice", "alto", "Ada", "2026-12-07")
    assert any("does not allow a released album" in line for line in lines)
    assert entry(lines)["commercial"] == "forbidden"


@pytest.mark.parametrize(
    ("bank_id", "part", "by", "message"),
    [
        ("My Voice", "tenor", "Ada", "lower case letters"),
        ("1voice", "tenor", "Ada", "lower case letters"),
        ("my_voice", "castrato", "Ada", "the part is one of"),
        ("my_voice", "tenor", " ", "say who"),
        ("my_voice", "tenor", 'A"da', "say who"),
        ("my_voice", "tenor", "A\\da", "say who"),
        ("my_voice", "tenor", "Ada\n$", "say who"),
        ("my_voice", "tenor", "Ada $(touch /tmp/x)", "say who"),
        ("my_voice", "tenor", "Ada `id`", "say who"),
        ("my_voice", "tenor", "Ada!!", "say who"),
        ("my_voice", "tenor", "Ada;rm", "say who"),
        ("my_voice", "tenor", "-Ada", "say who"),
        ("my_voice", "tenor", "A" * 81, "say who"),
    ],
)
def test_an_id_a_part_or_a_name_that_cannot_be_written_into_the_entry_is_refused(
    bank_id: str, part: str, by: str, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        VoiceTrainingRecipe().recipe(CORPORA["own"], bank_id, part, by, "2026-12-07")
