# Album Kind, M10 Concept, Tracklist and Cast Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** The first three album stages run: a model writes the concept and the tracklist and checks them, then a deterministic stage casts a voice per song from the licence-checked bank.

**Architecture:** `concept` and `tracklist` are `ModelStageExecutor` stages over `AlbumRecipes`, checked by `AlbumOutputChecks` (JSON parsed by `TracklistParser`, rules in `AlbumConceptCheck` and `TracklistCheck`). `cast` is `CastStageExecutor` over the M7 `VoiceCaster`. The brief's genre is checked against the genre library when the run is created.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` (stage plan rows 1 to 3, casting)

## Global Constraints

- Onion layering, one class per file, two `move_map.toml` entries per class; 100% branch coverage under the exact CI command.
- No model ever judges a rule a program can check. Findings are repaired once, then stop with `ALBUM_<STAGE>_INVALID`.

## Review Focus

- A tracklist whose song count differs from the brief, or that repeats a title, must stop the run before it is stored.
- A tracklist key, tempo or meter outside what the genre profile allows must name the song.
- Casting must use the run's own release, explicit, religious and political facts, and must never cast a voice the licence check refuses.
- An unknown genre must be refused before anything is spent.
- JSON in a code fence, with prose around it, must still parse.

## Rulings

- Ruling: album stays out of `CreateRun.PLANS` until `lyrics` to `engrave` exist (M13); a run that completed `cast` and then failed for want of an executor would spend money for nothing. The executors are proven by direct tests and one worker-level test with an injected plan.
- Ruling: the estimator prices `concept` and `tracklist` from their recipes and every later album stage at 0 until its milestone adds a figure.
- Ruling: the brief's `voice` is a part (`tenor`), else a style, else a bank id (`lem_ds25` or `lem_ds25:civet`) that limits casting to that bank. A mode is not forced: `VoiceCaster` picks among the bank's modes.
- Ruling: release means the plan holds `package`; religious and political come from the concept's own flags, and a religious genre profile (`worship_ccm`, `hymn`, `gospel`) is religious whatever the concept says.
- Ruling: the circle-of-fifths and arousal-arc checks are warnings in the spec, and a stage check can only block, so they wait for a place to report warnings.

## Tasks

- [x] `SongPlan`, `Tracklist`, `TracklistParser`, `AlbumConceptCheck`, `TracklistCheck`, tests first.
- [x] `AlbumOutputChecks`, a brief-aware check hook, recipes and the two prompt templates.
- [x] `CastStageExecutor`, estimator, genre check in `CreateRun`, runtime wiring.
- [x] Error codes, docs, snapshots, registration, changelog.
- [x] Gates under the CI command, review, push, open the PR stacked on #307.
