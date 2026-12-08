# Album Kind, M3 Pronunciation, Stress and Rhyme Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** Give the lyric checks of M4 deterministic answers to three questions: how is this word pronounced, which syllables are stressed, and do these two words rhyme.

**Architecture:** A `PronunciationsInterface` port in `interfaces/`. One adapter, `infrastructure/pronunciation/cmu_dict_pronunciations.py`, reads the CMU Pronouncing Dictionary vendored under `infrastructure/pronunciation/assets/` through `importlib.resources`. Three services (`SyllableStress`, `RhymeKeyFinder`, `RhymeClassifier`) and three models (`WordStress`, `RhymeKey`, `RhymeType`) hold the logic. Nothing imports a GPL library (ADR 0020).

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` ("Deterministic checks", "License boundary")

## Global Constraints

- Data, not the PyPI `cmudict` package (GPL-3). The dictionary, the Carnegie Mellon licence text and a source note (URL, fetch date, line count, SHA-256) sit beside each other in `assets/` and ship in the wheel; `tests/e2e/test_distribution.py` asserts all three.
- Layers: services take the port, never the adapter; only `runtime/` will construct the adapter (M4 wires it).
- 100% branch coverage; ruff, mypy `--strict`, `lint-imports`, bandit clean; no loose module functions.

## Rulings

- Ruling (function words): a one-syllable function word is stressed 0, as in the Rock Corpus, so prosody checks do not demand a beat on `the`. The list is a `ClassVar` in `SyllableStress`.
- Ruling (unknown words): the stress is a spelling guess (vowel groups, silent final `e` dropped, first syllable stressed) and `WordStress.estimated` is True so M4 can warn rather than fail. Cost if wrong: a few false syllable counts on invented words, which the warning surfaces.
- Ruling (rhyme families): stops, fricatives, affricates and nasals are the four families. Finer groupings (voicing pairs) were tried first and missed `rape`/`rate`, which a poet counts as a family rhyme.
- Ruling (variants): the first pronunciation is the main answer, and every other distinct stress pattern is kept in `WordStress.alternatives`, so M4's syllable-count check accepts any of them (`fire` is 1 or 2). Rhymes use `find_all` and `RhymeClassifier.best`, the strongest relation over all pairings (`tears`/`years`, `again`/`rain`).
- Ruling (reduced vowels): after the stress, AH, IH, IY and ER count as one sound in a tail, so `beautiful`/`dutiful` is perfect.
- Ruling (tokens): the adapter folds curly apostrophes and strips attached punctuation; `SyllableStress.of` raises `ValueError` for a token with no letters (`—`, `1999`), so M4 must filter tokens first. A word with no vowel in the dictionary (`hmm`) is one estimated syllable and has no rhyme key.
- Deferred (from the fresh review): the key's onset can include the previous syllable's coda (`contain`/`obtain` count as perfect, not identical), and a rhyme on a final secondary stress (`yesterday`/`today`) is missed by design. Both are warnings-level for M4, not blockers.

## Review Focus

- `paybacks` (secondary stress after the primary): the key still starts at the primary vowel.
- A word with no stress digit above 0 (`the`): falls back to its last vowel.
- Vowel-first words (`i`, `enough`): empty onset, no crash.
- `pain`/`paint` and `paint`/`pain`: additive then subtractive, not symmetric.
- Dictionary comments (`# place, danish`), `word(2)` variants, blank lines and `;;;` lines parse.

## Tasks

1. Models `WordStress`, `RhymeKey`, `RhymeType` with interfaces, move-map entries, and `RhymeType` in the enum-protocol test.
2. Port and adapter, with the vendored data and its notice; wheel assertions.
3. `SyllableStress`, `RhymeKeyFinder`, `RhymeClassifier` with interfaces and move-map entries.
4. Gates: full suite at 100% coverage, `-m distribution`, import-linter, mypy, bandit.
