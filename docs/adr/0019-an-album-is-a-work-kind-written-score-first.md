# ADR 0019: An album is a work kind, written score-first

Status: accepted. Amended 2026-12-07: see the amendment at the end.

## Context

The pipeline writes books, novels and screenplays. The next work is an album: lyrics, a melody and chords for each song,
engraved sheet music, and sung, mixed, mastered audio, all from one idea. No open model emits syllable-aligned, singable
lead sheets, but a language model can write a structured score that deterministic code then checks. Design and sources:
`docs/superpowers/specs/2026-12-06-album-design.md` and `docs/research/album-prosody-and-rhyme.md`.

## Decision

- `BookKind.ALBUM` is a new, additive enum value. The name `Book` is a known misnomer for a generic work; renaming it to
  `WorkKind` would break the SDK and the contract snapshots, so the rename waits for contract v2.
- The pipeline is **score-first**: lyrics, then harmony, then melody. The melody stage writes `score/song_NN.json`, the
  single source of truth. Sheet music, MIDI, vocal guide and the rendered audio are all derived from it, so the page
  always matches what is heard. Every stage after `melody` reads only that file.
- Stages, in order: `concept`, `tracklist`, `cast`, `lyrics`, `harmony`, `melody`, `engrave`, `arrange`, `render_band`,
  `sing`, `polish_vocals`, `mix`, `master`, `artwork`, `package`. `--no-release` stops after `engrave`.
- A per-song stage skips songs already stored, redrafts once with the checker's findings, then fails with
  `ALBUM_<STAGE>_INVALID`.
- Rhyme, syllable counts and meter are counted by code, never judged by a model.
- An album run requires the S3 or file artifact store; stems are too large for the SQL artifact store, and the run is
  refused at creation otherwise.
- The run is fully automatic, with no review pause. The release package therefore discloses lyrics, music and vocals as
  AI-generated, and never invents an ISRC, ISWC or UPC.

## Consequences

- Each stage reuses the existing machinery: stage recipes, the model stage executor with one repair call, the story-bible
  parser pattern for checks, the process runner for tools.
- Checkers land before the kind, and the kind before the stage executors, one pull request each, as for screenplays.
- The three M0 spikes (LLM melody, vocal chain, engraving) gate the first `src/` change; a failed pass bar changes the plan.

## Amendment (2026-12-07)

What shipped differs from the decision above in three ways. Current behaviour is in [ALBUMS.md](../ALBUMS.md).

- **The storage requirement is not built.** Creating a run makes no check of the artifact store. `ei book create` keeps an
  album, its stems included, in its local SQLite state file (`state.db` in the state folder), and nothing requires S3.
- **Failures differ by kind of stage.** The per-song *model* stages (`lyrics`, `harmony`, `melody`) redraft once with the
  checker's findings, then fail with `ALBUM_<STAGE>_INVALID`. The per-song *tool* stages (`engrave`, `render_band`, `sing`,
  `mix`, `master`, `package`) do not redraft: a tool that fails stops the run with `STAGE_OUTPUT_INVALID`.
- **Only `ei book create` can start an album.** The REST API, the SDK, MCP, ACP and `ei run create` refuse every album
  brief with `RUN_KIND_UNSUPPORTED`, because the brief has no way to ask for no release.
