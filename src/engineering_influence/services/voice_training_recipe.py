# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The steps for training a voice from a singing corpus, ending in a catalog entry the voice registry can read."""

import re
from typing import ClassVar

from engineering_influence.models.music.training_corpus import TrainingCorpus
from engineering_influence.models.music.voice_part import VoicePart
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.services.interfaces.voice_training_recipe_interface import (
    VoiceTrainingRecipeInterface,
)


class VoiceTrainingRecipe(VoiceTrainingRecipeInterface):
    """A list of steps for a person to run: nothing here trains, downloads or changes anything. The DiffSinger commands
    are the ones its own ``docs/GettingStarted.md`` gives, read on 2026-12-07, and the recipe says what that
    documentation leaves out. The catalog entry starts with the hard range of the part (``docs/research/vocal-ranges.md``)
    as both its ranges, unmeasured, and is made fail-closed: it needs a ``license`` attestation (the maker's permission
    or your own rights), the terms are unreviewed and the vocoder's output terms are unstated, so the voice may not
    sing a release until the person attests all three. The name is written into a TOML string and a shell line, so it
    is limited to letters, digits, spaces and a few marks, and refused otherwise, never escaped."""

    RANGES: ClassVar[dict[str, tuple[str, str]]] = {
        "soprano": ("C4", "A5"),
        "mezzo": ("A3", "F5"),
        "alto": ("F3", "E5"),
        "tenor": ("C3", "G4"),
        "baritone": ("G2", "E4"),
        "bass": ("E2", "C4"),
    }
    NAME: ClassVar[re.Pattern[str]] = re.compile(r"[^\W_](?:[^\W_]|[ .,'_()-]){0,79}")
    PLACEHOLDER: ClassVar[str] = "https://example.com/replace-with-your-own-page"

    def recipe(
        self, corpus: TrainingCorpus, bank_id: str, part: str, by: str, today: str
    ) -> tuple[str, ...]:
        """The recipe, one printable line each."""
        if not Voicebank.ID.fullmatch(bank_id):
            raise ValueError(
                "a voice id is lower case letters, digits and underscores, starting with a letter"
            )
        if part not in {p.value for p in VoicePart}:
            raise ValueError(f"the part is one of {', '.join(p.value for p in VoicePart)}")
        by = by.strip()
        if not self.NAME.fullmatch(by):
            raise ValueError(
                "say who is training the voice in letters, digits, spaces and . , ' _ ( ) - (up to 80), "
                "because the name is written into a catalog entry and a shell line"
            )
        low, high = self.RANGES[part]
        link = corpus.source_url or self.PLACEHOLDER
        terms = corpus.terms_url or link
        credit = corpus.credit.replace("{by}", by)
        lines = [
            f"Training {bank_id} ({part}) from {corpus.name}.",
            "Nothing here trains, downloads or changes anything: these are steps for you to run.",
            "",
            f"Licence: {corpus.licence}.",
            f"Read at {link} on {corpus.retrieved}."
            if corpus.source_url
            else "A corpus of your own.",
            f"Credit: {credit}.",
            f"Language: {', '.join(corpus.languages)}"
            + (f"; {corpus.hours:g} hours." if corpus.hours else "."),
        ]
        if not corpus.commercial_ok:
            lines.append(
                "This licence does not allow a released album: the voice would be registered as forbidden."
            )
        lines += [f"Note: {note}" for note in corpus.notes]
        lines += ["", "1. Get the corpus (the maker's own steps):"]
        lines += [f"     {step}" for step in corpus.download]
        lines += [
            "2. Lay it out as a DiffSinger raw dataset: a folder `my_raw_data/` with `wavs/` (one .wav or .flac for each",
            "   take) and `transcriptions.csv` with the columns `name`, `ph_seq`, `ph_dur`: the file name without its",
            "   extension, the space-separated phonemes, and each phoneme's length in seconds (DiffSinger's",
            "   docs/BestPractices.md). A dictionary file maps each word to its phonemes. `ei` also asks the variance",
            "   model to predict durations and pitch, and DiffSinger's variance data needs more columns for that:",
            "   `ph_num` for durations, and `note_seq` and `note_dur` for pitch. A corpus that has phones and",
            "   durations only (the Lem corpus, as its page describes it) does not have them: you would add them.",
            "3. Copy a template from `configs/templates` in your DiffSinger checkout to `my_config.yaml` and set",
            "   `raw_data_dir` and `binary_data_dir` (docs/GettingStarted.md), and the speaker, language and",
            "   dictionary (docs/BestPractices.md).",
            "4. In the checkout, with the Python environment DiffSinger was installed in:",
            "     python scripts/binarize.py --config my_config.yaml",
            f"     python scripts/train.py --config my_config.yaml --exp_name {bank_id} --reset",
            f"   The model lands in `checkpoints/{bank_id}/`. A GPU is the practical way to do this.",
            "5. Train the variance model, which predicts how long each phone lasts and how the pitch moves, from a",
            f"   variance config, with `--exp_name {bank_id}_variance`. The generic `train.py` command above is the only",
            "   one the documentation gives; it does not name the variance config, so take it from `configs/templates`.",
            f"6. Check that `checkpoints/{bank_id}` and `checkpoints/{bank_id}_variance` are both under the checkout",
            "   `EI_DIFFSINGER_HOME` names: that is the layout `ei` looks for (docs/ALBUMS.md). The documentation does",
            "   not say where an ONNX export lands, and `ei` does not need one.",
            "7. Listen to it with DiffSinger's own `scripts/infer.py` on a .ds file. `ei` cannot sing a voice for you to",
            "   hear before step 9: `--no-release` stops at the sheet music, and a release needs the voice attested.",
            f"8. Save the entry below as `{bank_id}.toml` in a folder `EI_VOICE_CATALOGS` names. Set the part's real",
            "   range and name its styles. Each mode is the speaker name in your DiffSinger config: `ei` passes it as",
            "   `--spk`. Replace any link that says `replace-with-your-own-page`. Add each checkpoint file and its",
            "   sha256 (`shasum -a 256 <file>`); the registry records them, but the singer does not check them yet.",
            "   A checkpoint is a pickle, which runs code when it is loaded: use only ones you trained.",
            f'9. Record what you checked, in this order: `ei voices attest {bank_id} license --by "{by}"` once the maker',
            "   has said a released album may use the voice (or you hold the rights to your own), then",
            f'   `ei voices attest {bank_id} terms_review --by "{by}"` once you have read the terms, and',
            f'   `ei voices attest {bank_id} vocoder --by "{by}"` once you know the vocoder\'s output may be used',
            "   commercially. Until then `ei voices list` says it cannot sing a release.",
            "",
            "# the catalog entry",
            "[[voicebank]]",
            f'id = "{bank_id}"',
            f'name = "{bank_id}"',
            'version = "0.1"',
            f'developer = "{by}"',
            f'homepage_url = "{link}"',
            f'terms_url = "{terms}"',
            f'terms_retrieved = "{today}"',
            'terms_sha256 = ""',
            f'commercial = "{"permission" if corpus.commercial_ok else "forbidden"}"',
            'vocoder = "the vocoder you trained or fine-tuned with"',
            'vocoder_output_commercial = "unstated"',
            f'credit = "{credit}"',
            'religious = "unstated"',
            'political = "unstated"',
            'explicit = "unstated"',
            f'part = "{part}"',
            f'hard_low = "{low}"',
            f'hard_high = "{high}"',
            f'safe_low = "{low}"',
            f'safe_high = "{high}"',
            "range_measured = false",
            'styles = ["neutral"]',
            'modes = ["default"]',
            "checkpoints = []",
            f'evidence = ["{link}", "{terms}"]' if terms != link else f'evidence = ["{link}"]',
        ]
        return tuple(lines)
