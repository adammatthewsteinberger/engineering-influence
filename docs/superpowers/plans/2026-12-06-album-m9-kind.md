# Album Kind, M9 The Kind Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** Make `album` a book kind a person can ask for: the enum value, a validated brief with album settings, the stage plan, the CLI flags, and the guards that keep an album out of the book publishing path. Starting an album run stays refused until its first stage executors exist.

**Architecture:** `BookKind.ALBUM`; a pure `AlbumSpec` in `models/music/` carried by `BookBrief.album`; a pydantic `AlbumBriefV1` nested in `BookBriefV1`; `AlbumRecipes` holds the 15-stage plan. `CreateRun` can build an album run from an injected plan (`release=False` stops it after `engrave`) but its built-in plans leave `album` out, so the answer today is the existing `RUN_KIND_UNSUPPORTED`. This is the same gate the screenplay kind had between #174 and its plan (ADR 0017).

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` ("Brief, genre profiles, voice bank", "Stage plan"); ADR 0019.

## Global Constraints

- Onion layering, one class per file, two `move_map.toml` entries per class; 100% branch coverage under the exact CI command.
- Additive and compatible: a brief without `album` reads exactly as before; every contract snapshot change is a new optional field or a new enum value.
- Never publish: no album reaches the KDP path.

## Review Focus

- `album` is set if and only if `kind` is `album`; an album brief with `target_words`, `trim_size`, `violence` or `heat` is refused with a message naming the field.
- A stored run written before this change (a brief with no `album` key) still decodes; a stored album run round-trips with its settings.
- A book config naming `kind = "album"` is refused, not typeset.
- `--songs` outside 1 to 20, `--album-minutes` that cannot fit the songs (1:30 to 6:00 each), and an unknown or missing `--genre` fail with `BRIEF_INVALID` before any run is saved.
- `--no-release` on a non-album kind is refused, not ignored.

## Rulings

- Ruling: creating an album run stays refused (`RUN_KIND_UNSUPPORTED`) until M10 ships the first executors. A run that could be created but not advanced would fail at stage one with `STAGE_KIND_UNSUPPORTED`; refusing at the start is kinder and costs nothing.
- Ruling: the estimator waits for M10. Per-song token budgets need the prompt templates, which do not exist yet; `CostEstimator` is untouched.
- Ruling: `AlbumRecipes` lists the stage names only. Its `recipe()` raises `ValueError` for every stage until the prompts exist, the same contract `ScreenplayRecipes` has for a stage it lacks.
- Ruling: a genre's existence (`GENRE_UNKNOWN`) is checked when the run is created, with the plan, in M10, because that wiring reads `EI_GENRE_PROFILES`. Here the brief checks only that the genre is a name.
- Ruling: the artifact-store check (stems are too big for SQL rows) lands with the first stage that writes audio, M14.
- Ruling: `voice` is one lowercase token (a part such as `tenor`, a style such as `warm`, or a voice id `bank:mode`); casting in M10 reads it. It is not checked against the registry here.
- Ruling: `BookConfigV1.kind` accepts the three book kinds only, so an album is refused at the config and the config's schema does not change.

## Tasks

- [x] `BookKind.ALBUM`, `AlbumSpec`, `BookBrief.album`, codec; tests first.
- [x] `AlbumBriefV1`, `BookBriefV1.album`; `BookConfigV1` refusal.
- [x] `AlbumRecipes`; `CreateRun(release=...)` and album guards.
- [x] CLI flags.
- [x] Snapshots, registration, docs, changelog; gates, review, push, PR stacked on #306.

## Ledger

- Ruling: `BookConfigV1.kind` narrows to a `Literal` of the three book kinds, so its published schema now lists the enum inline instead of by `$ref`; the accepted values are unchanged, and an album config is refused. Accepting `album` and rejecting it in a validator would have advertised a value the contract refuses.
- Ruling: `AlbumRecipes` has no `RECIPES` and `recipe()` always raises, so no dead branch needs coverage; a recipe table arrives with the first executor (M10).
