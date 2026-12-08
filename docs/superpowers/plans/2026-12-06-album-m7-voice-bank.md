# Album Kind, M7 Voice Bank Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** Make voices a license-checked registry that casting reads, so a release can only be sung by a voice whose terms allow it and whose terms a person has said they read.

**Architecture:** `models/music/` gains `Voicebank` (a bank's licence facts and singing range), `Voice` (`bank:mode`), `Attestation`, `CastingNeed`, `VoiceRequest` and `Eligibility`. `services/` gains `VoicebankParser` (TOML table to model), `VoiceEligibility` (the fail-closed rules) and `VoiceCaster` (one lead voice, then the best fit per song). The port `interfaces/VoiceBankInterface` is read by `infrastructure/voice_bank/TomlVoiceBank`, which reads the shipped `catalog.toml`, then extra folders, and appends attestations to a file the person names.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` ("Voice bank"); ADR 0022.

## Global Constraints

- Onion layering, one class per file, two `move_map.toml` entries per class; 100% branch coverage under the exact CI command.
- The registry is metadata only: the package never downloads or bundles a voicebank.
- Fail closed: a term a bank does not state is never read as allowed.
- Shipped files live inside the package and are asserted in `tests/e2e/test_distribution.py`.

## Review Focus

- A bank whose terms page changed after it was reviewed must need a new review (the attestation hash must equal the catalog's).
- A bank that bans, or only half-allows, religious, political or explicit content must be ruled out for an album that has it, even as a draft.
- Casting with every bank unreviewed must say what to attest; casting with every bank forbidden must say why, and attesting must not offer to fix it.
- A user catalog that reuses a shipped bank id replaces it; a bad file names itself.
- An attestation file that is hand-edited into nonsense fails the load and names the file.

## Rulings

- Ruling: only the four free-for-commercial banks ship in `catalog.toml`. The paid banks (TIGER, Miyo, Peiton) and the banks that ban religious content (Laru Mine, KYANN, Nishiren Gard, AI星音ユウ) are not listed, because their terms were not read first-hand; a catalog entry that guesses at licence terms is worse than none. A user adds them in a catalog folder, and the research note keeps the reasons.
- Ruling: `terms_sha256`, checkpoint hashes and `range_measured` ship empty or false. No hash was fetched and none is invented; an empty catalog hash is matched only by an attestation with an empty hash, so recording a hash later makes every earlier review stale, and an unmeasured range is a stated claim, not a measurement.
- Ruling: `ei voices` (list, show, attest) is deferred to M10 with the other CLI and runtime wiring; this milestone ships the model, the rules and the adapter.
- Ruling: `EI_VOICE_CATALOGS` and `EI_VOICES_ATTESTATIONS` are read by the runtime wiring in M10, so they are not in `CONFIGURATION.md` yet; the adapter takes both as constructor arguments. The `attest` error already names `EI_VOICES_ATTESTATIONS`.
- Ruling: the CHiAKi bank is assumed mezzo. Its terms changed three times in November 2026, so it ships with an empty hash and needs a fresh review before any release.

- Ruling: an attestation counts only when its date is on or after the bank's `terms_retrieved`, because the catalog ships with empty hashes and a hash check alone would never mark a review stale. CHiAKi's vocoder output is `unstated` (its page names the vocoder licence, not the output's), so it also needs a `vocoder` attestation.

## Deferred minors (from the review)

- Dates accept any `date.fromisoformat` form and future dates; `cast` does not report requests no bank fits; `Voice.bank_id` and styles are not checked against a vocabulary; CHiAKi's `terms_url` and evidence paths differ; Hanami and CHiAKi hard bands are estimates, not sourced (`range_measured = false` says so).

## Tasks

- [x] Models, parser, eligibility and caster, tests first.
- [x] Port, TOML adapter, shipped catalog; distribution test.
- [x] Register classes and three error codes; changelog fragment.
- [ ] Gates under the CI command, `-m distribution`, review, push, open the PR stacked on #304.
