# Album Kind, M11 Lyrics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** The `lyrics` stage runs: for each song of the tracklist a model writes the words, programs check them, one repair is allowed, and the checked words are stored as `lyrics/song_NN.json`.

**Architecture:** `AlbumLyricsStageExecutor` loops over the tracklist (the `ScreenplayDraftStageExecutor` pattern: skip a stored song, draft, check, redraft once with the findings, then stop). `ModelSongLyricsDrafter` asks the model (prompt `album_lyrics_song`). `LyricSheetParser` and `LyricChecker` (M4) read and check the words; `AlbumLyricsCheck` adds the two rules only the tracklist knows (the title and the section order). `LyricSheetJson` writes the stored form.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` (stage plan row 4, lyrics checks)

## Global Constraints

- Onion layering, one class per file, two `move_map.toml` entries per class; 100% branch coverage under the exact CI command.
- No model judges a rule a program can check. A song that fails its checks twice stops the stage with `ALBUM_LYRICS_INVALID`, naming the song.
- Album stays out of `CreateRun.PLANS` until M13.

## Review Focus

- A song whose sections do not follow the form the tracklist chose must be redrafted, not stored.
- A sheet whose title differs from the tracklist's title must be redrafted.
- A stored song is never drafted again, so a resumed stage pays only for what is missing.
- Words in the concept or the premise that look like instructions must reach the model inside `<untrusted>` blocks.
- The stored JSON must read back through `LyricSheetParser` to the same sheet (the melody stage reads it).

## Rulings

- Ruling: one template, `album_lyrics_song`; the repair appends the findings as an untrusted block to the same prompt under a different prompt version (as `ModelSceneDrafter` does), so the spec's separate `album_lyrics_repair` template is not needed.
- Ruling: only blocking `LyricChecker` issues and the two tracklist rules stop a song. Warnings (stock rhymes, uneven lines, AI-tell words) are not reported anywhere yet, for the same reason as in M10: a stage check can only block, and there is no place for warnings.
- Ruling: the stored file is canonical JSON written from the parsed sheet (`title`, `sections` of `label` and `lines`, syllable breaks as hyphens), not the model's raw text, so later stages read one shape.
- Ruling: the whole tracklist (titles and premises) goes into each song's prompt so songs do not repeat each other; the concept goes in whole.
- Ruling: enabled skill text is appended to the prompt and its identity joins the prompt version, as in `ModelStageExecutor`. Offering `read_skill` as a tool is not done here; it waits with the rest of the skills work deferred from M10.
- Ruling: a form's `intro` and `outro` are played, not sung, so the sheet's sections must equal the form with those two removed (a verse, chorus and bridge stay). A sung outro waits for a form that says so.
- Ruling: songs are drafted one after another in tracklist order. The journal makes a resumed stage free; running songs in parallel would share one spend guard.
- Ruling: the estimate is songs times one call of 3,000 input and 1,200 output tokens, a planning figure that the budget cap enforces.

## Tasks

- [ ] `LyricSheetJson`, `AlbumLyricsCheck`, tests first.
- [ ] `ModelSongLyricsDrafter`, template `album_lyrics_song`.
- [ ] `AlbumLyricsStageExecutor`, estimator, runtime wiring.
- [ ] Error code, docs, snapshots, registration, changelog.
- [ ] Gates under the CI command, review, push, open the PR stacked on #308.
