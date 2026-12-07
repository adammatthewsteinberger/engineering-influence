# Album Kind, M6 Genre Profile Library Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** Make genres data: a validated `GenreProfile`, a TOML parser, and a library that ships twelve profiles in the wheel and reads more from user folders.

**Architecture:** `models/music/GenreProfile` (frozen, validated), `services/GenreProfileParser` (TOML table to model), port `interfaces/GenreProfileLibraryInterface`, adapter `infrastructure/music_profiles/TomlGenreProfileLibrary` reading `genres/*.toml` through `importlib.resources`, then extra folders (a later file with the same name replaces an earlier one).

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` ("Genre profiles")

## Global Constraints

- Onion layering, one class per file, two `move_map.toml` entries per class; 100% branch coverage under the exact CI command.
- Style limits are warnings; physics limits (hard range, 1:30 to 6:00, loudness) stay out of profiles.
- Shipped files live inside the package and are asserted in `tests/e2e/test_distribution.py`.

## Review Focus

- A user file that reuses a shipped name replaces it; a bad user file names itself in the error and fails the load.
- Every shipped profile must load; a typo in one must fail a test, not a run.
- A profile with a swing above 1, a tempo band outside 30 to 300, or an unknown section label is refused with a message that names the field.

## Rulings

- Ruling: the checkers keep their M5 defaults and are not yet handed a profile. The profile carries every limit they use (length band, first-chorus window, hook band, mean interval, borrowed chords); the stage executors (M11 and M12) pass the profile in, so the checkers change once, with their callers.
- Ruling: `EI_GENRE_PROFILES` is read by the runtime wiring in M10, not here, so it is not in `CONFIGURATION.md` yet; the library takes the folders as a constructor argument.
- Ruling: profile numbers are starting points from the spec's examples (folk and hymn step inertia 0.51, pop 0.02) and common practice, not measured data; users reshape them with their own files.

## Tasks

- [x] `GenreProfile`, parser, port, library, tests first.
- [x] Twelve shipped profiles; distribution test.
- [x] Register classes and two error codes; changelog fragment.
- [ ] Gates under the CI command, `-m distribution`, review, push, open the PR stacked on #303.
