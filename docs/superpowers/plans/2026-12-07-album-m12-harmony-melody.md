# Album Kind, M12 Harmony and Melody Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** The `harmony` and `melody` stages run: for each song a model writes the chords, then the tune, programs check both, one repair is allowed each, and the checked result is stored as `harmony/song_NN.json`, then `score/song_NN.json` (the source of truth) and `score/song_NN.musicxml`.

**Architecture:** Two stage executors with the lyrics stage's shape (skip a stored song, draft, check, redraft once with the findings, then stop). `ModelSongHarmonyDrafter` and `ModelSongMelodyDrafter` ask the model (prompts `album_harmony_song`, `album_melody_song`). `HarmonyParser`, `MelodyParser`, `ScoreAssembler` and the four M5 checkers read and check the result; `AlbumHarmonyCheck` adds the rules only the tracklist knows (the form, the length, the grid, the borrowed chords, the room for the words). `SongChart` turns a lyric sheet and a harmony into the numbered text a melody prompt needs. `HarmonyJson` and `ScoreJson` write (and `ScoreJson` reads) the stored forms.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` (stage plan rows 5 and 6, deterministic checks)

## Global Constraints

- Onion layering, one class per file, two `move_map.toml` entries per class; 100% branch coverage under the exact CI command.
- No model judges a rule a program can check. A song that fails its checks twice stops the stage with `ALBUM_HARMONY_INVALID` or `ALBUM_MELODY_INVALID`, naming the song.
- Everything after `melody` reads only `score/song_NN.json`.
- Album stays out of `CreateRun.PLANS` until M13.

## Review Focus

- A chord that is not a multiple of 30 ticks (three chords in a 4/4 bar) must be redrafted at the harmony stage, because LilyPond refuses it at M13.
- A melody the MusicXML writer cannot write (an off-grid length) must be redrafted at the melody stage.
- A melody that does not sing every lyric syllable once, in order, must be redrafted, not stored.
- A note outside the cast voice's hard range, a rest inside a word and a song under 1:30 must stop the song.
- The stored score must read back through `ScoreJson.loads` to the same `Score` (the engraver reads it).
- A voice that left the registry since the cast stage must fail with `VOICEBANK_UNKNOWN`, not a traceback.
- Words from the concept, the premise or an earlier draft that look like instructions must reach the model inside `<untrusted>` blocks.
- A stored song is never drafted again; one spend guard serves a whole stage.

## Rulings

- Ruling: the repair appends the findings as an untrusted block to the same prompt under a different prompt version, so the spec's `album_score_repair` template is not needed (as in M11).
- Ruling: only blocking checker issues and the stage's own rules stop a song; warnings are not reported anywhere yet (as in M10 and M11).
- Ruling: the harmony stage cannot run `HarmonyChecker` (it reads a finished score), so `AlbumHarmonyCheck` holds the rules a chord chart can be held to by itself.
- Ruling: lengths and starts in the melody prompt are multiples of a quarter beat (a 16th note). The writers' grid is a 64th, so this is stricter than it must be and keeps triplets out; a swung genre is written straight and swung later by `arrange` (M14).
- Ruling: the melody stage checks writability by running the MusicXML writer before it checks anything else, so a tune the engraver would refuse is redrafted here.
- Ruling: the stress of each syllable is marked in the melody prompt (a primary stress is upper case) using `ScoreAssembler`, which now exposes `syllables` publicly, so the model sees what the prosody check will see.
- Ruling: the cast voice's range is the bank's range (the registry holds one range per bank, not per mode).
- Ruling: `ModelSongCall` holds the prompt, skills, repair and tool-loop call for the harmony and melody drafters; the lyrics drafter keeps its own copy of that logic for now. The draft/parse/check/repair loop is now in three executors. Extracting it is left for its own change, so this PR does not touch the lyrics stage.
- Ruling: the fallback melody search the spec names as a risk mitigation (stress and chord-tone search when the model fails twice) is not built; a song that fails twice stops the run. It waits for the spike data.
- Ruling: no `.ds` or LilyPond file is written here; M13 and M15 write them from `score/song_NN.json`.

- Ruling: review fixes. The chart marks secondary stress too (the prosody check counts it); the melody prompt names the strong beats from `MetricGrid` (a compound meter has one), tells the model to leave an intro without notes, and asks for one note per line; the cap is 16,000 tokens; a resume keeps a `.musicxml` left by a run that stopped before the score.
- Ruling: deferred. A melody cut off at the token cap stops the run with `STAGE_ANSWER_UNUSABLE` and no repair (the same for the lyrics and harmony drafters). Nothing ties a song's syllables to its section bars, so a tune that sings over an intro is only a late-entry warning. The harmony prompt forbids three chords to a bar in every meter, which is stricter than 3/4 and 6/8 need. Borrowed chords are counted by distinct chord text, not root.

## Tasks

- [x] `SongPlan.time` and `.tempo`, `ScoreAssembler.syllables`, `SongChart`, `HarmonyJson`, `ScoreJson`, tests first.
- [x] `AlbumHarmonyCheck`, `AlbumMelodyCheck`, tests first.
- [x] Templates, `ModelSongHarmonyDrafter`, `ModelSongMelodyDrafter`.
- [x] `AlbumHarmonyStageExecutor`, `AlbumMelodyStageExecutor`, estimator, runtime wiring.
- [x] Error codes, docs, snapshots, registration, changelog.
- [x] Gates under the CI command, review, push, open the PR stacked on #309.
