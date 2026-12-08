# Album Kind, M17 Mix and Master Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** The `mix` stage sums each song's voice and band stems into one recording cut to the score's length. The `master` stage sets that recording to streaming loudness under a true-peak ceiling and checks it against the mastering gate. Both are registered; neither is reachable from a run yet, because `--no-release` stops at `engrave` and a release is refused until M18.

**Architecture:** Three ports: `MixMasterInterface` (sum stems, set the level), `LoudnessMeterInterface` and `AudioInspectorInterface`. Adapters: `FfmpegMixMaster` and `FfmpegEbur128Meter` run ffmpeg as a subprocess; `WaveAudioInspector` reads the samples with the standard library. `MasteringGate` holds the limits; `MixLevels` holds the balance. `AlbumMixStageExecutor` and `AlbumMasterStageExecutor` are the stages.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` (stage plan rows 12 and 13, the mastering row of the checks table, ports and adapters, milestone M17); `docs/research/mastering-for-streaming.md`

## Global Constraints

- Onion layering, one class per file, two `move_map.toml` entries per class; 100% branch coverage under the exact CI command.
- ffmpeg runs only as a subprocess through `ProcessRunnerInterface` with `ToolLimits` and an allow-listed environment; nothing GPL or LGPL is imported.
- Tests inject fakes; no `monkeypatch.setattr` on production code.
- Blocking: true peak above -1 dBTP, NaN, clipping, long silence. Warnings: integrated off -14 +/-1 LUFS, album spread above 1.5 LU, short-term maximum above -8 LUFS. Output 24-bit 44.1 kHz.

## Review Focus

- A stem longer than the score (FluidSynth's tail) is cut; a stem shorter than the score (the voice) still gives a mix of the score's length.
- The voice is the polished take only when `qc/polish_NN.json` says `polished` is true, whatever is in the store.
- A mix that sums past full scale is not clipped before the level is set (float mix); a mono voice and a 22.05 kHz stem are placed in a 44.1 kHz stereo mix.
- A limiter that takes loudness back is corrected once; a master that still cannot be made safe is blocked, never stored.
- A song with a master is not mastered again; a record stored before a crash is not rewritten with different bytes (the store is write-once).
- Digital silence and NaN give a clear failure, never a made-up loudness.
- ffmpeg missing is one clear error before any subprocess runs.

## Rulings

- Ruling: one port, `MixMasterInterface`, with `mix` and `master`, as the spec names it; one adapter, `FfmpegMixMaster`. The loudness meter and the inspector are separate ports because the gate needs them on the mix and on the master.
- Ruling: the inspector is standard library only (`array`, `struct`). `wave` reads neither 24-bit nor floating-point WAV, and numpy is not a core dependency. Blocks of a tenth of a second keep a song to a few seconds of work. `pyloudnorm` is not added (it would change the lock file); the real-ffmpeg toolchain test checks the master against the target through ffmpeg's own meter.
- Ruling: the mix is `pcm_f32le`. The sum of stems passes full scale, and a 16- or 24-bit mix would clip before the master's gain is set.
- Ruling: every stem is cut to `Score.seconds` (the M14 finding), and the mix ends with a quarter-second fade (half the song for a very short one). Reverb tails after the last bar are lost; they are only the synthesizer's decay.
- Ruling: the levels are fixed (voice 0, drums and bass -6, the rest -9 dB), not measured. The master's gain comes from the loudness of the whole mix, so the balance does not change the loudness. Balance by listening is a later change.
- Ruling: the master is a gain and a limiter, never a compressor ("do not over-compress"). The limiter is set 1.5 dB under the ceiling and runs at four times the sample rate. The real ffmpeg showed 24 dB of extra gain on noise left a true peak of +0.6 dBTP with a limiter at the sample rate, and under -1 with the oversampled one; the gate still blocks any master that is over.
- Ruling: the gain is the target minus the mix's integrated loudness, kept to -30 to +24 dB; after the first master it is corrected once if the result is more than 0.3 LU off. Two passes, not a search: a limiter that bites hard is better reported by a warning than iterated.
- Ruling: silence is blocking above six seconds in a row (the spec says "long silence" and gives no number). A song may open on a bar of rest; a fermata at the end can hold a few seconds.
- Ruling: clipping is a sample within 0.01% of full scale in the master; the limiter ceiling is 2.5 dB under, so any such sample means something went wrong.
- Ruling: the records are `qc/master_NN.json` (stored before the master, only when absent) and `qc/master_album.json` (stored once every song has a master, from the songs' own records, so a resume rebuilds it). The master WAV is stored last and marks the song done.
- Ruling: one new error code, `MASTERING_NOT_CONFIGURED` (500), for a missing ffmpeg and for an out-of-range `EI_MASTER_LUFS` or `EI_MASTER_TRUE_PEAK`. A blocked or failed song reuses `STAGE_OUTPUT_INVALID`, as the other album stages do.
- Ruling: ffmpeg is `EI_FFMPEG`, else the `audiobook` extra's bundled one, else `ffmpeg` on `PATH`. `AlbumPreflight` also locates it when `release` is true. `amix=normalize=0` needs ffmpeg 4.4 or newer.
- Ruling: the review found that ffmpeg copies the first input's tags (the vocal's) into the mix and the master, and that a non-UTF-8 tag made the meter crash on decoding ffmpeg's log, leaving a stored mix that could never be mastered. Mix and master now pass `-map_metadata -1 -fflags +bitexact`, every input is read with `-f wav`, and the meter turns undecodable output into a failed measurement. It also found that ffmpeg prints `-70.0` LUFS, not `-inf`, for a recording under its gate: a reading at or under -70.0 is now silent, so it is refused. A stem shorter than the score is padded (`apad`), so the mix is never shorter than the song. `imageio_ffmpeg` runs `ffmpeg -version` outside the process runner when it looks the binary up, so `BundledFfmpegFinder` does it when ffmpeg is wanted, not when the stage executors are built for every kind of run; `IMAGEIO_FFMPEG_EXE` still outranks the bundled binary, and `EI_FFMPEG` outranks both.
- Deferred minors: the limiter delays the master 5 ms (the fade hides it); the gate compares a true peak ffmpeg rounds to a tenth, so -0.96 passes a -1.0 ceiling (the 1.5 dB headroom makes it unlikely); a second pass is spent when the gain is clamped at +24 on both; a float mix over full scale has no unit-level test (the toolchain test covers heavy gain).
- Ruling: rendering has no price. ffmpeg is local CPU.
- Ruling: CI gets an `ffmpeg` apt step for the toolchain job; the Homebrew ffmpeg on this machine fails to start (a missing x265 library), so the toolchain test was run here with the bundled binary through `EI_FFMPEG`.

## Tasks

- [x] `AudioFacts`, `LoudnessMeasurement`, `MixStem`, the three ports, `WaveAudioInspector`, `FfmpegEbur128Meter`, `FfmpegMixMaster`, tests first.
- [x] `MasteringGate`, `MixLevels`, `AlbumMixStageExecutor`, `AlbumMasterStageExecutor`, tests first.
- [x] Preflight, runtime wiring, `MASTERING_NOT_CONFIGURED`, `EI_FFMPEG`, `EI_MASTER_LUFS`, `EI_MASTER_TRUE_PEAK`, docs, move_map, changelog, CI step.
- [x] A `toolchain` test with the real ffmpeg.
- [x] Gates under the CI command, review, push, open the PR stacked on #314.
