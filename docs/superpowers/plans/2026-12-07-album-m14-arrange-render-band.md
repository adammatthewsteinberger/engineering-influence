# Album Kind, M14 Arrange and Render Band Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** The `arrange` stage turns each stored `score/song_NN.json` into MIDI: the vocal guide and a band (drums, bass and the genre's chord instruments), seeded and humanized. The `render_band` stage turns each band part into a WAV stem with FluidSynth. Both are registered; neither is reachable from a run yet, because `--no-release` stops at `engrave` and a release is refused until M18.

**Architecture:** `Arranger` reads a `Score` and a `GenreProfile` and returns an `Arrangement` (tracks of `BandNote`). `DrumGrooves` holds the drum patterns by name and meter. `MidiWriter` gains `write_band`, which writes the whole band or one part of it. `AlbumArrangeStageExecutor` stores the MIDI. `AccompanimentRendererInterface` is the port to a synthesizer; `FluidSynthRenderer` is the adapter and runs the `fluidsynth` binary as a subprocess under limits. `AlbumRenderBandStageExecutor` renders each stored part to `stems/song_NN/<part>.wav`.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` (stage plan rows 8 and 9, ports and adapters, milestone M14)

## Global Constraints

- Onion layering, one class per file, two `move_map.toml` entries per class (one, `interface_style = "port"`, for a class behind a port in `interfaces/`); 100% branch coverage under the exact CI command.
- FluidSynth runs only as a subprocess through `ProcessRunnerInterface` with `ToolLimits`; nothing GPL or LGPL is imported.
- The arrangement is a pure function of the score, the genre profile and the seed: no clock, no global random state.
- Tests inject fakes; no `monkeypatch.setattr` on production code.

## Review Focus

- The same score, genre and seed give the same bytes; a different seed gives different humanization and the same notes.
- Every band note sits inside the song's bars and every pitch and velocity is a legal MIDI value, for every shipped genre and every shipped meter (4/4, 3/4, 6/8, 12/8).
- A genre with no bass instrument has no bass part; a groove of `none` has no drum part.
- A song with a stored band file is not arranged again; the band file is stored last, so it marks the song as done.
- `render_band` renders only the parts that `arrange` stored, skips a stem that is stored, and stops, naming the song and the part, when FluidSynth fails.
- FluidSynth or its SoundFont missing is one clear error before any subprocess runs.

## Rulings

- Ruling: the arrangement is seeded from the run and the song (the first eight bytes of the sha256 of `run_id:number`), not from a stored random value. The seed is recorded in the band file's conductor track as a text event, so the bytes reproduce from the artifact alone.
- Ruling: no separate `Humanizer` class. Humanizing (swing on the off-beat eighths, a few ticks of timing drift, velocity variation) is a private step of `Arranger`; it has no use outside it.
- Ruling: the part names come from the General MIDI family of the program (`piano`, `guitar`, `bass`, `synth_pad` and so on), with `drums` for the drum kit. Two programs of one family get a `_2` suffix. A program in the bass family (32 to 39) plays the bass line; every other program plays chords, held for the organ, strings and pad families and strummed or arpeggiated for the rest.
- Ruling: `arrange` stores `midi/song_NN_vocal.mid` (the existing `MidiWriter.write`: melody with lyrics, for the singer), then `midi/song_NN_band_<part>.mid` for each part, then `midi/song_NN_band.mid` (every part) last. The part files exist because FluidSynth renders one MIDI file to one WAV, and the mix needs the parts apart. This adds files to the spec's `midi/song_NN_{band,vocal}.mid`; it removes none.
- Ruling: `render_band` reads the stored part files, not the score. They are a pure function of the score and the genre, and a part list that came from the score would have to repeat the arranger's decisions. A resume renders only the stems that are not stored.
- Ruling: the groove names are validated by `GenreProfile` (`drum_groove` must be one of `GenreProfile.GROOVES`), so a user's genre file with a typo is refused when it is loaded, not when the run reaches `arrange`. The ten shipped grooves are the set.
- Ruling: meters outside 4/4, 3/4, 6/8 and 12/8 get a plain pulse (kick on the first beat, hat on every beat), not a refusal: the profile allows any meter.
- Ruling: one new error code, `RENDERER_NOT_FOUND` (500), for FluidSynth or its SoundFont missing; the message says which and how to fix it. A failed render reuses `STAGE_OUTPUT_INVALID`, as the engrave stage does.
- Ruling: rendering has no price. FluidSynth is local CPU, as LilyPond is. `EI_RENDER_MICRO_USD_PER_SECOND` and the spend consent arrive with `sing` (M15), the first stage that can spend.
- Ruling: `AlbumPreflight` also locates the renderer when `release` is true, so a release run fails before anything is saved. It is not reachable until M18 opens the gate, like the release casting probe beside it.
- Ruling: this machine has no FluidSynth and no SoundFont, so the adapter is tested with fakes and the real-render toolchain test skips when either is missing. CI installs `fluidsynth` and `fluid-soundfont-gm` in its own step, as it does for LilyPond. The first real render therefore happens in CI.
- Ruling: the SoundFont is `EI_SOUNDFONT`, else the first of the usual install paths that exists. The package bundles none (MuseScore_General, MIT, joins the `worker-music` image at M19).
- Ruling: the review found the bass's fifth was a fixed seven semitones above the slash bass, which is wrong on slash, diminished and augmented chords; it is now the chord's own fifth above the chord's root. It also found a relative `EI_SOUNDFONT` gave FluidSynth a path that points nowhere from the scratch folder (silent WAV, exit 0): the path is made absolute, and a WAV whose loudest sample is under 16 of 32767 is a failed render. Swung or very short notes could strike a pitch that was still sounding, and a synthesizer's note-off ends every voice of a key: such a note now cuts the earlier one at the new strike.
- Ruling: CI's first real render showed FluidSynth plays on until every voice dies away: a 10.7 s song gave a 17.9 s stem (a 7.2 s tail with FluidR3_GM). The adapter keeps the whole render; trimming to the score's length is the mix stage's job (M17), which has the score. The toolchain test's bound is the score's length plus 12 s, and a render shorter than the song still fails. The spec's 50 ms target holds for where the sound starts, not where it ends.
- Deferred minors: a stored part file from an earlier attempt is still rendered if the genre's instruments change between attempts; a FluidSynth timeout surfaces as the runner's error without the song and part (the engrave stage is the same); the toolchain test skips, not fails, when CI lacks FluidSynth, (its length bound now comes from CI's measurement, above).

## Tasks

- [x] `BandNote`, `BandTrack`, `Arrangement`, `GenreProfile.GROOVES`, `DrumGrooves`, `Arranger`, `MidiWriter.write_band`, tests first.
- [x] `AlbumArrangeStageExecutor`, tests first.
- [x] `RenderedAudio`, `AccompanimentRendererInterface`, `FluidSynthRenderer`, `AlbumRenderBandStageExecutor`, preflight, runtime wiring, tests first.
- [x] A `toolchain` test with real FluidSynth (skips without it); error code, docs, snapshots, registration, changelog, CI step.
- [x] Gates under the CI command, review, push, open the PR stacked on #311.
