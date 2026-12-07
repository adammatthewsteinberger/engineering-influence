# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The ``voices`` command: see which voices may sing an album, and record what a person has checked."""

import argparse
import sys
from datetime import date

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interactions.cli.interfaces.voices_cli_interface import (
    VoicesCliInterface,
)
from engineering_influence.interfaces.training_corpora_interface import (
    TrainingCorporaInterface,
)
from engineering_influence.interfaces.voice_bank_interface import VoiceBankInterface
from engineering_influence.models.music.attestation import Attestation
from engineering_influence.models.music.casting_need import CastingNeed
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.services.interfaces.voice_eligibility_interface import (
    VoiceEligibilityInterface,
)
from engineering_influence.services.interfaces.voice_training_recipe_interface import (
    VoiceTrainingRecipeInterface,
)


class VoicesCli(VoicesCliInterface):
    """``voices list`` says, for each bank, whether it may sing a released album and what stands in the way; ``show``
    gives one bank's terms and the facts behind them; ``attest`` records that a person read the terms, holds the licence
    or checked the vocoder, in the file ``EI_VOICES_ATTESTATIONS`` names. Nothing is downloaded: a person gets a bank
    from its maker and accepts its terms. ``train`` prints the steps for training a voice from a singing corpus and
    the catalog entry to keep it under; it trains and downloads nothing. Exit 0 on success, 2 when a bank or corpus is
    unknown or the attestation cannot be kept. What a bank's catalog says is printed as it is."""

    def __init__(
        self,
        bank: VoiceBankInterface,
        eligibility: VoiceEligibilityInterface,
        today: date,
        corpora: TrainingCorporaInterface,
        recipe: VoiceTrainingRecipeInterface,
    ) -> None:
        """Read banks from `bank`, judge them with `eligibility`, date a record `today`, and write training recipes
        for the corpora in `corpora` with `recipe`."""
        self._bank = bank
        self._eligibility = eligibility
        self._today = today
        self._corpora = corpora
        self._recipe = recipe

    def register(self, subparsers: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
        """Add ``voices list``, ``show``, ``attest`` and ``train``."""
        voices = subparsers.add_parser("voices", help="see which voices may sing an album")
        commands = voices.add_subparsers(dest="voices_command", required=True)
        commands.add_parser(
            "list", help="every voicebank, its voices and whether it may sing a release"
        )
        show = commands.add_parser("show", help="one voicebank's terms and facts")
        show.add_argument("bank", help="the bank's id, such as lem_ds25")
        attest = commands.add_parser(
            "attest", help="record that you checked a bank's terms, licence or vocoder"
        )
        attest.add_argument("bank", help="the bank's id")
        attest.add_argument("kind", choices=Attestation.KINDS, help="what you checked")
        attest.add_argument("--by", required=True, help="your name, kept with the record")
        train = commands.add_parser(
            "train", help="the steps to train a voice from a singing corpus (trains nothing)"
        )
        train.add_argument("bank", help="the id to give the new voice, such as my_voice")
        train.add_argument(
            "--corpus", required=True, help="a corpus id; `own` is your own recordings"
        )
        train.add_argument(
            "--part", required=True, choices=[p.value for p in VoicePart], help="the part it sings"
        )
        train.add_argument("--by", required=True, help="your name, kept in the catalog entry")

    def run(self, arguments: argparse.Namespace) -> int:
        """Run the chosen subcommand and return the exit status."""
        try:
            if arguments.voices_command == "list":
                return self._list()
            if arguments.voices_command == "show":
                return self._show(self._find(arguments.bank))
            if arguments.voices_command == "train":
                return self._train(arguments)
            return self._attest(arguments)
        except (ApplicationError, ValueError) as error:
            print(f"error: {getattr(error, 'message', str(error))}", file=sys.stderr)
            return 2

    def _list(self) -> int:
        attestations = self._bank.attestations()
        need = CastingNeed(release=True)
        for bank in self._bank.banks():
            verdict = self._eligibility.check(bank, attestations, need)
            status = "may sing a release" if verdict.eligible else "cannot sing a release yet"
            voices = ", ".join(voice.id for voice in bank.voices())
            print(f"{bank.id}  {bank.range.part.value}  {bank.commercial}  {status}")
            print(f"    voices: {voices}")
            for reason in (*verdict.blocked, *verdict.unverified):
                print(f"    - {self._safe(reason, 300)}")
        return 0

    def _show(self, bank: Voicebank) -> int:
        verdict = self._eligibility.check(
            bank, self._bank.attestations(), CastingNeed(release=True)
        )
        print(
            f"{bank.id}: {self._safe(bank.name)} {self._safe(bank.version)}, by {self._safe(bank.developer)}"
        )
        print(f"get it from: {self._safe(bank.homepage_url)}")
        print(f"terms: {self._safe(bank.terms_url)} (read {self._safe(bank.terms_retrieved)})")
        print(
            f"commercial: {bank.commercial}; vocoder output commercial: {bank.vocoder_output_commercial}"
        )
        print(
            f"religious: {bank.religious}; political: {bank.political}; explicit: {bank.explicit}"
        )
        print(f"credit: {self._safe(bank.credit) or 'none required'}")
        print(f"voices: {', '.join(voice.id for voice in bank.voices())}")
        for reason in (*verdict.blocked, *verdict.unverified):
            print(f"- {self._safe(reason, 300)}")
        return 0

    def _train(self, arguments: argparse.Namespace) -> int:
        corpora = {corpus.id: corpus for corpus in self._corpora.corpora()}
        if arguments.corpus not in corpora:
            raise ValueError(
                f"no corpus is named {arguments.corpus!r}; the corpora are {', '.join(sorted(corpora))}"
            )
        if any(bank.id == arguments.bank for bank in self._bank.banks()):
            raise ValueError(f"{arguments.bank!r} is already a voicebank; choose another id")
        for line in self._recipe.recipe(
            corpora[arguments.corpus],
            arguments.bank,
            arguments.part,
            arguments.by,
            self._today.isoformat(),
        ):
            print(line)
        return 0

    def _attest(self, arguments: argparse.Namespace) -> int:
        bank = self._find(arguments.bank)
        hashed = bank.terms_sha256 if arguments.kind == "terms_review" else ""
        self._bank.attest(
            Attestation(bank.id, arguments.kind, hashed, arguments.by, self._today.isoformat())
        )
        print(f"recorded: {self._safe(arguments.by)} checked {arguments.kind} for {bank.id}")
        if arguments.kind == "terms_review":
            print(
                f"this attests the terms as the catalog records them: {self._safe(bank.terms_url)}, "
                f"read {self._safe(bank.terms_retrieved)}, sha256 {bank.terms_sha256 or 'not recorded'}. "
                "Read the live page yourself first; a changed page needs a new review."
            )
        return 0

    @staticmethod
    def _safe(text: str, limit: int = 120) -> str:
        """Catalog text on one line: anything not printable becomes a space, and long text is cut."""
        flat = " ".join("".join(c if c.isprintable() else " " for c in text).split())
        return flat if len(flat) <= limit else flat[: limit - 1] + "…"

    def _find(self, bank_id: str) -> Voicebank:
        for bank in self._bank.banks():
            if bank.id == bank_id:
                return bank
        raise ApplicationError(
            code="VOICEBANK_UNKNOWN",
            message=f"no voicebank is named {bank_id!r}; ei voices list shows them",
            http_status=404,
        )
