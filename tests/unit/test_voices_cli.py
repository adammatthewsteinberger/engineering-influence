# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The voices command lists banks, shows one, and records an attestation a person made."""

import argparse
from collections.abc import Callable, Sequence
from datetime import date

import pytest

from engineering_influence.infrastructure.voice_bank.toml_training_corpora import (
    TomlTrainingCorpora,
)
from engineering_influence.interactions.cli.voices_cli import VoicesCli
from engineering_influence.interfaces.voice_bank_interface import VoiceBankInterface
from engineering_influence.models.music.attestation import Attestation
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.services.voice_eligibility import VoiceEligibility
from engineering_influence.services.voice_training_recipe import VoiceTrainingRecipe


class Bank(VoiceBankInterface):
    def __init__(self, banks: Sequence[Voicebank]) -> None:
        self._banks = tuple(banks)
        self.kept: list[Attestation] = []

    def banks(self) -> tuple[Voicebank, ...]:
        return self._banks

    def attestations(self) -> tuple[Attestation, ...]:
        return tuple(self.kept)

    def attest(self, attestation: Attestation) -> None:
        self.kept.append(attestation)


def run(bank: Bank, *argv: str) -> int:
    cli = VoicesCli(
        bank,
        VoiceEligibility(),
        date(2026, 12, 6),
        TomlTrainingCorpora(),
        VoiceTrainingRecipe(),
    )
    parser = argparse.ArgumentParser()
    cli.register(parser.add_subparsers(dest="command"))
    return cli.run(parser.parse_args(["voices", *argv]))


def test_list_says_which_banks_may_sing_a_release_and_why_not(
    make_bank: Callable[..., Voicebank], capsys: pytest.CaptureFixture[str]
) -> None:
    bank = Bank([make_bank(), make_bank(id="b_bank", commercial="forbidden")])
    assert run(bank, "list") == 0
    out = capsys.readouterr().out
    assert "lem_ds25  baritone  free  cannot sing a release yet" in out
    assert "voices: lem_ds25:civet, lem_ds25:quoll" in out
    assert "ei voices attest lem_ds25 terms_review" in out
    assert "b_bank  baritone  forbidden  cannot sing a release yet" in out


def test_an_attested_bank_may_sing(
    make_bank: Callable[..., Voicebank], capsys: pytest.CaptureFixture[str]
) -> None:
    bank = Bank([make_bank()])
    assert run(bank, "attest", "lem_ds25", "terms_review", "--by", "Ada") == 0
    assert "recorded: Ada checked terms_review for lem_ds25" in capsys.readouterr().out
    assert bank.kept == [Attestation("lem_ds25", "terms_review", "", "Ada", "2026-12-06")]
    run(bank, "list")
    assert "lem_ds25  baritone  free  may sing a release" in capsys.readouterr().out


def test_a_licence_attestation_keeps_no_terms_hash(make_bank: Callable[..., Voicebank]) -> None:
    bank = Bank([make_bank(terms_sha256="a" * 64)])
    run(bank, "attest", "lem_ds25", "license", "--by", "Ada")
    run(bank, "attest", "lem_ds25", "terms_review", "--by", "Ada")
    assert [a.terms_sha256 for a in bank.kept] == ["", "a" * 64]


def test_show_prints_the_terms_and_facts(
    make_bank: Callable[..., Voicebank], capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(Bank([make_bank(credit="")]), "show", "lem_ds25") == 0
    out = capsys.readouterr().out
    assert "terms: https://bank.example/terms (read 2026-12-06)" in out
    assert "get it from: https://bank.example\n" in out  # where SINGER_NOT_FOUND sends you
    assert "credit: none required" in out and "voices: lem_ds25:civet" in out


def test_an_unknown_bank_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(Bank([]), "show", "nope") == 2
    assert "no voicebank is named 'nope'" in capsys.readouterr().err
    assert run(Bank([]), "attest", "nope", "license", "--by", "Ada") == 2


def test_a_bad_attestation_is_refused_not_a_crash(
    make_bank: Callable[..., Voicebank], capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(Bank([make_bank()]), "attest", "lem_ds25", "license", "--by", " ") == 2
    assert capsys.readouterr().err.startswith("error:")


def test_a_later_bank_is_found_after_earlier_ones_are_passed_over(
    make_bank: Callable[..., Voicebank], capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(Bank([make_bank(id="a_bank"), make_bank(id="b_bank")]), "show", "b_bank") == 0
    assert capsys.readouterr().out.startswith("b_bank:")


def test_a_terms_review_says_what_it_attests(
    make_bank: Callable[..., Voicebank], capsys: pytest.CaptureFixture[str]
) -> None:
    run(Bank([make_bank()]), "attest", "lem_ds25", "terms_review", "--by", "Ada")
    out = capsys.readouterr().out
    assert "https://bank.example/terms, read 2026-12-06, sha256 not recorded" in out
    assert "Read the live page yourself first" in out
    run(
        Bank([make_bank(terms_sha256="a" * 64)]),
        "attest",
        "lem_ds25",
        "terms_review",
        "--by",
        "Ada",
    )
    assert "sha256 " + "a" * 64 in capsys.readouterr().out
    run(Bank([make_bank()]), "attest", "lem_ds25", "license", "--by", "Ada")
    assert "Read the live page" not in capsys.readouterr().out


def test_catalog_text_cannot_inject_control_characters_or_run_on(
    make_bank: Callable[..., Voicebank], capsys: pytest.CaptureFixture[str]
) -> None:
    hostile = "Vocal: X\x1b[2J\x07\nsecond line " + "y" * 400
    run(Bank([make_bank(credit=hostile)]), "show", "lem_ds25")
    line = next(x for x in capsys.readouterr().out.splitlines() if x.startswith("credit: "))
    assert "\x1b" not in line and "\x07" not in line
    assert line.startswith("credit: Vocal: X [2J second line yyy")
    assert line.endswith("…") and len(line) <= len("credit: ") + 120


def test_train_prints_the_steps_and_a_catalog_entry_and_trains_nothing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        run(
            Bank([]),
            "train",
            "my_voice",
            "--corpus",
            "lem_singing",
            "--part",
            "tenor",
            "--by",
            "Ada",
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "python scripts/binarize.py --config my_config.yaml" in out
    assert "--exp_name my_voice_variance" in out and "[[voicebank]]" in out
    assert 'ei voices attest my_voice terms_review --by "Ada"' in out


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (("my_voice", "--corpus", "nope", "--part", "tenor", "--by", "Ada"), "no corpus is named"),
        (("lem_ds25", "--corpus", "own", "--part", "tenor", "--by", "Ada"), "already a voicebank"),
        (("My Voice", "--corpus", "own", "--part", "tenor", "--by", "Ada"), "lower case letters"),
    ],
)
def test_train_refuses_what_it_cannot_write_a_recipe_for(
    make_bank: Callable[..., Voicebank],
    capsys: pytest.CaptureFixture[str],
    arguments: tuple[str, ...],
    message: str,
) -> None:
    assert run(Bank([make_bank()]), "train", *arguments) == 2
    assert message in capsys.readouterr().err
