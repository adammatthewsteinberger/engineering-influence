# Album Kind, M20 `ei voices train` Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** `ei voices train` prints a recipe for training a voice from a singing corpus, ending in a catalog entry the voice registry reads and that fails closed.

**Architecture:** `TrainingCorpus` (model) and `TrainingCorporaInterface` (port) with `TomlTrainingCorpora` reading a shipped `corpora.toml`; `VoiceTrainingRecipe` (service) writes the lines; `VoicesCli` gets a `train` subcommand.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` (voice bank, "train-your-own path"; M20)

## Global Constraints

- The package never downloads a corpus or a voicebank, and the recipe runs nothing.
- Every licence fact is read from the maker's own page and carries the date it was read; what could not be confirmed is not shipped.
- A catalog entry made here is fail-closed: unreviewed terms, vocoder output `unstated`, no checkpoints.

## Review Focus

- The generated entry is accepted by the real `VoicebankParser` and is not eligible for a release until attested.
- A bank id or name that cannot be written into TOML or a shell line is refused, not escaped.
- Nothing in the recipe or docs claims training was run, or states a licence the sources did not.

## Rulings

- Ruling: the spec's two corpora were "carried without a verified link". Lem's own page confirms the Lem Singing Corpus (CC BY 4.0, English and Japanese, 10.04 hours, plus a CC BY-NC-SA synthetic extension). Project AI-dol English could not be found on any primary page, so it is not shipped; the research note says so.
- Ruling: the licence was read from the maker's page, not the Hugging Face dataset card, which was not read. The page does not say whether a model trained from the corpus is "the Lem voicebank", so the recipe and docs list that as unsettled and the entry's `vocoder_output_commercial` stays `unstated`.
- Ruling: the recipe only prints. Training needs a GPU and hours, and the package has no tool to run DiffSinger's training, so `train` would be a claim it cannot back. The DiffSinger commands are quoted from its `docs/GettingStarted.md`; the variance model's command and the export location are not documented there, and the recipe says that.
- Ruling: `own` is a pseudo-corpus. It carries the consent warning (a voice that is not yours needs written consent covering a synthetic copy), since a trained voice is a likeness.
- Ruling: the entry's starting range is the part's hard range from `docs/research/vocal-ranges.md` as both ranges, unmeasured; `styles` and `modes` are placeholders the registry requires non-empty. The first test of the skeleton found `styles = []` refused.
- Ruling: no new error code: an unreadable corpora catalog is `VOICEBANK_INVALID`; an unknown corpus or a bad id is a `ValueError`, printed with exit 2 like the other `voices` errors.
- Ruling: the review found four defects in the first recipe and they are fixed: the name was checked only for quotes and backslashes, so `$( )`, backticks and `!` reached the printed shell lines (the name is now limited to letters, digits, spaces and `. , ' _ ( ) -`, up to 80, and refused otherwise); the text said checkpoint hashes are enforced when only the registry records them (the singer does not check them: it now says so); a step told you to sing through `--no-release`, which stops at the sheet music (replaced by DiffSinger's own `infer.py`); and the data layout lacked the `ph_num`, `note_seq` and `note_dur` columns the variance model `ei` calls needs.
- Ruling: both corpora register as `commercial = "permission"`, so a `license` attestation is also needed. For Lem it records the maker's answer on whether the corpus's terms or the Lem voicebank's terms cover a trained model; for `own` it records your rights or a singer's written consent. The Lem entry's `terms_url` is the voicebank terms page, with both pages as evidence, and the `own` credit carries your name.
- Ruling: the corpus model refuses non-finite hours, non-text list items and any quote, backslash or control character, and the loader turns any malformed table into `VOICEBANK_INVALID`.
- Deferred minors: user corpora folders (`EI_VOICE_CATALOGS` holds banks only); a corpus's file checksum; a command that pins the trained checkpoints, and a singer that checks them (ADR 0021); a safe range narrower than the hard range, to give the casting checks a warning band; an attestation that is tied to a generated entry rather than to a bank id and a date.

## Tasks

- [x] `TrainingCorpus`, `TrainingCorporaInterface`, `TomlTrainingCorpora`, `corpora.toml`, tests first.
- [x] `VoiceTrainingRecipe`, the `train` subcommand, wiring, tests.
- [x] Docs, research note, changelog, move_map.
- [ ] Gates, review, push, open the PR stacked on #317.
