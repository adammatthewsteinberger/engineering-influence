# Album Kind, M1 Foundations Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Land the decisions and the guard rail the album feature rests on (four ADRs, four research notes, a GPL-import architecture rule) and define the M0 spikes that gate any `src/` work.

**Architecture:** M1 touches no runtime code. It records the decisions of the approved design as ADRs 0019 to 0022, files the research behind them under `docs/research/`, and adds one more rule to the existing architecture metrics so GPL-licensed Python libraries can never be imported into this MIT package. M0 spikes are throwaway experiments whose written results decide whether M2 onward proceeds as designed.

**Tech Stack:** Markdown, Python 3.12, pytest, the existing `tests/architecture/` harness, ruff, import-linter.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md`

**Scope note:** The spec spans milestones M0 to M20. Per the writing-plans scope check, each later milestone gets its own plan once M0 reports. This plan covers M0 definition and M1 only.

## Global Constraints

- Repo is MIT. GPL-3 tools (LilyPond, MuseScore, pedalboard, matchering, DawDreamer, phonemizer, espeak-ng, abjad, PyPI `cmudict`) are subprocess-only, never imported.
- Banned import names: `cmudict`, `pronouncing`, `pedalboard`, `matchering`, `dawdreamer`, `phonemizer`, `abjad`, `ly`, `mingus`, `espeakng`.
- Onion order: errors < models < contracts < interfaces < services < controllers < repositories|infrastructure < interactions < runtime.
- Do not add author-owned manuscripts or profiles to this public repo (CLAUDE.md).
- No voicebank, SoundFont or model weight is bundled or mirrored.
- Never invent ISRC, ISWC or UPC. Release disclosure marks lyrics, music and vocals as AI-generated.
- Stage files by name; never `git add -A`. Never name a folder `prompts`, `chapters`, `archive`, or a package `build`.
- Every PR carries a `changelog.d/` fragment. Agents never publish or push (AGENTS.md).

## Review Focus

- A banned import inside an `if TYPE_CHECKING:` block: still counts (the rule is a license rule, not a runtime rule).
- A banned name appearing only as a substring (`from engineering_influence.ly_rics import x`, `import pronouncing_helpers`): must not count; only the top-level module name matches.
- `import cmudict as c` and `from cmudict import entries` and `import abjad.core`: all three count.
- A banned import in `tests/` or `scripts/`: out of scope, because the metric walks `src/` only.
- ADR text claiming a voicebank's terms without a dated source: the research note must carry the retrieval date and URL for every license claim.

---

### Task 1: GPL library import rule

**Files:**
- Modify: `tests/architecture/architecture_metrics.py` (constant near line 56, new method, entry in `all()` near line 90)
- Modify: `tests/architecture/test_rules.py` (`RULES` list)
- Create: `tests/architecture/test_gpl_rule.py`

**Interfaces:**
- Produces: `GPL_LIBRARIES: set[str]` constant and `ArchitectureMetrics.gpl_imports() -> int`, reported under the key `"gpl_library_imports_anywhere"`.

- [ ] **Step 1: Write the failing test** in `tests/architecture/test_gpl_rule.py`. Build a throwaway source tree with `tmp_path` and pass it as `ArchitectureMetrics(source=tmp_path)`, mirroring how `effectful_imports` is already exercised. Name and assertions:
  - `test_import_of_a_banned_library_counts_once`: file `services/a.py` containing `import cmudict` yields `gpl_imports() == 1`.
  - `test_from_import_and_submodule_and_alias_all_count`: `from cmudict import entries`, `import abjad.core`, `import pedalboard as p` yield `3`.
  - `test_type_checking_guarded_import_still_counts`: banned import under `if TYPE_CHECKING:` yields `1`.
  - `test_lookalike_names_do_not_count`: `import pronouncing_helpers`, `from engineering_influence.ly_rics import x` yield `0`.
  - `test_every_layer_is_checked`: banned import placed in `models/`, `infrastructure/` and `runtime/` yields `3`.

- [ ] **Step 2: Run to verify it fails.** Run `uv run pytest tests/architecture/test_gpl_rule.py -v`. Expected: FAIL with `AttributeError: ... has no attribute 'gpl_imports'`.

- [ ] **Step 3: Implement.** Add `GPL_LIBRARIES = {"cmudict", "pronouncing", "pedalboard", "matchering", "dawdreamer", "phonemizer", "abjad", "ly", "mingus", "espeakng"}` beside `EFFECTFUL`. Add `gpl_imports(self) -> int` using `_all_imports` (not `_runtime_imports`, so guarded imports count) and comparing `module.split(".")[0]` against the set, over every file in `self._files`. Register it in `all()` as `"gpl_library_imports_anywhere"` with a docstring naming the license reason.

- [ ] **Step 4: Register the rule.** Insert `"gpl_library_imports_anywhere"` in `RULES` in `tests/architecture/test_rules.py` in sorted position (after `files_under_a_legacy_layer_name`).

- [ ] **Step 5: Verify.** Run `uv run pytest tests/architecture -v`. Expected: all PASS, including `test_the_rule_holds_everywhere[gpl_library_imports_anywhere]` at zero violations. Then `uv run ruff check tests/architecture && uv run ruff format --check tests/architecture`. Expected: clean.

- [ ] **Step 6: Commit.**

```bash
git add tests/architecture/architecture_metrics.py tests/architecture/test_rules.py tests/architecture/test_gpl_rule.py
git commit -m "test(architecture): forbid importing GPL libraries anywhere in the package"
```

### Task 2: Research notes with dated sources

**Files:**
- Create: `docs/research/album-prosody-and-rhyme.md`, `docs/research/vocal-ranges.md`, `docs/research/singing-voicebank-licences.md`, `docs/research/mastering-for-streaming.md`

**Interfaces:**
- Produces: the four notes the ADRs in Tasks 3 to 4 cite by relative path.

- [ ] **Step 1: Write each note** from the findings recorded in the spec sections "License boundary", "Brief, genre profiles, voice bank", "Deterministic checks" and the research bullet list in the session summary. Format, per existing `docs/research/open-source-tts-on-macos.md`: BLUF first, then evidence. Every license or numeric claim carries `source, URL, retrieved 2026-12-06` and a tier (primary, peer-reviewed, secondary, weak) per the research-search-and-source-quality skill. Where evidence is thin, say so in the text; do not round to a quotable number.
  - prosody note: Hayes & Kaun 1996 relative stress, Liao 2024 80.8%, ReLyMe rules, TeleMelody durations, Plecháč 2026 (no LLM judge for rhyme/meter), Pattison rhyme stability, the `pronouncing` secondary-stress bug.
  - vocal-ranges note: hard range = union of sources, safe range = intersection, the per-part ranges, Titze tessitura, Hamilton & Pearce 5 to 7 st hook band.
  - voicebank note: the four free banks, the three paid, the four religious-excluded, vocoder `output_commercial` status, terms-snapshot rule. Add a plain "not legal advice" line.
  - mastering note: -14 LUFS is a playback reference not a mandate, true peak at most -1 dBTP, ffmpeg ebur128, ISRC/ISWC/UPC never invented, DDEX AI credits, USCO Part 2, distributor AI policies.

- [ ] **Step 2: Verify.** Run `grep -c "retrieved 2026-12-06" docs/research/{album-prosody-and-rhyme,vocal-ranges,singing-voicebank-licences,mastering-for-streaming}.md`. Expected: every file nonzero.

- [ ] **Step 3: Commit** the four files by name with message `docs(research): album prosody, ranges, voicebank licences, streaming mastering`.

### Task 3: ADR 0019 (album kind, score-first) and ADR 0020 (license boundary)

**Files:**
- Create: `docs/adr/0019-an-album-is-a-work-kind-written-score-first.md`, `docs/adr/0020-gpl-tools-run-as-subprocesses-and-cmudict-data-is-vendored.md`

**Interfaces:**
- Consumes: Task 1's rule name and Task 2's notes.
- Produces: ADR numbers 0019 and 0020, cited by Task 4.

- [ ] **Step 1: Write both ADRs** in the structure of ADR 0018: `Status: accepted`, then Context, Decision, Consequences, bullets in the house voice.
  - 0019 decides: `BookKind.ALBUM` as an additive enum value (the `Book` naming is a known misnomer, rename deferred to contract v2); the score JSON is the single source of truth; everything after `melody` reads only it; per-song stage skip/redraft/fail with `ALBUM_<STAGE>_INVALID`; stage list from the spec; `--no-release` stops after `engrave`; album runs require the S3 or file artifact store.
  - 0020 decides: GPL tools via `ProcessRunnerInterface` only; the rule `gpl_library_imports_anywhere` and the banned list; CMUdict data from cmusphinx vendored with its notice under `assets/`; syllable and rhyme logic reimplemented; `music21` and `pyloudnorm` only in the `test` extra.

- [ ] **Step 2: Verify** with `grep -l "^Status: accepted" docs/adr/0019-*.md docs/adr/0020-*.md`. Expected: both listed.

- [ ] **Step 3: Commit** both by name: `docs(adr): 0019 album kind and 0020 license boundary`.

### Task 4: ADR 0021 (vocal rendering) and ADR 0022 (voice bank and casting)

**Files:**
- Create: `docs/adr/0021-vocals-are-sung-by-diffsinger-and-polished-only-if-qc-passes.md`, `docs/adr/0022-voices-come-from-a-license-checked-registry-and-casting-fails-closed.md`

**Interfaces:**
- Consumes: Task 2 voicebank note.

- [ ] **Step 1: Write both ADRs** in the same structure.
  - 0021 decides: DiffSinger sings the exact score from `.ds` files; ACE-Step 1.5 cover mode is optional polish; the QC gate (notes within 50 cents at least 85%, Whisper WER at most 15%, speaker-embedding drift) and the fall back to the DiffSinger take; engines run in their own venvs with pinned commits; checkpoints must carry sha256; no full-human review pause, so the release discloses AI authorship.
  - 0022 decides: metadata-only registry; the package never downloads or bundles a bank; casting policy (`commercial` free, or `paid_license` with attestation; vocoder `output_commercial` must be yes or signed off; content restrictions vs genre and concept; religious genres exclude `no_proselytizing` and `banned`); stale terms hash marks "needs re-review"; `ei voices list|show|install|add|attest`; credit templates flow to metadata; errors `VOICEBANK_LICENSE_UNVERIFIED` and `NO_ELIGIBLE_VOICE`.

- [ ] **Step 2: Verify** `ls docs/adr | tail -4` shows 0019 to 0022 with no number gaps or duplicates.

- [ ] **Step 3: Commit** by name: `docs(adr): 0021 vocal rendering and 0022 voice bank`.

### Task 5: Changelog fragment and the full gate

**Files:**
- Create: `changelog.d/<name>.md`, following the format of existing fragments (read `changelog.d/README.md` first)

- [ ] **Step 1: Write the fragment** describing the new architecture rule and the album ADRs, under the category the README names for internal or docs changes.

- [ ] **Step 2: Run the gates** from AGENTS.md: `uv run ruff check . && uv run ruff format --check . && uv run lint-imports && uv run pytest tests/architecture -q`. Expected: exit code 0 for every command. Read the output rather than trusting a pipe status (project memory: verify exit codes).

- [ ] **Step 3: Commit** the fragment by name and stop. Do not push (AGENTS.md).

### Task 6: M0 spike briefs (throwaway; results gate M2)

**Files:**
- Create: `docs/research/album-spike-0-llm-melody.md`, `album-spike-a-vocal-chain.md`, `album-spike-b-engraving.md`, each starting as a brief and ending as a results report

Spikes live outside `src/` and are labelled throwaway. Keeping any code they produce is a new request that returns for approval.

- [ ] **Step 1: Spike 0, LLM melody.** Brief: generate 20 songs through draft harmony and melody prompts, validate with a prototype of the planned checks, record first-pass and post-repair pass rates, listen to samples. Pass bar: at least 70% post-repair pass on blocking checks; below that, switch the plan to a constrained-search fallback for melody.
- [ ] **Step 2: Spike A, vocal chain.** Brief: render a golden score through DiffSinger with each of the four free banks on Apple Silicon, record timing; test whether Lotte V banks render with the OpenVPI vocoder; run ACE-Step 1.5 cover mode on 10 songs x 3 seeds. Pass bar from the spec: at least 85% of notes within 50 cents and WER at most 15% in at least 70% of tries, else polish is deferred.
- [ ] **Step 3: Spike B, engraving.** Brief: hand-build a lead sheet in LilyPond 2.24, 2.26 and Verovio covering chord names, hyphens and extenders, verses, repeats; record which engraver handles each and the Debian/arm64 install story.
- [ ] **Step 4: Commit** the three briefs by name. Each spike's results section is filled by its own session; M2 starts only after all three report.

---

## Self-Review

- **Spec coverage:** M1 (ADRs 0019 to 0022, four research notes, GPL rule) maps to Tasks 1 to 4; M0 to Task 6. M2 to M20 are deliberately out of scope pending spike results, stated in the scope note.
- **Step scan:** code steps pin names, files and the one algorithmic choice (`_all_imports`, top-level name match); documentation steps pin required contents and a grep check.
- **Type consistency:** `gpl_imports` method and `"gpl_library_imports_anywhere"` key are used identically in Tasks 1 and 3.
- **Proportion:** plan is shorter than the spec; no code blocks beyond commit commands.
