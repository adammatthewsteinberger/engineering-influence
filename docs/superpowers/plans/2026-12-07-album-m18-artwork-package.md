# Album Kind, M18 Artwork and Package Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** The `artwork` stage paints the album's cover. The `package` stage encodes every master for a distributor, writes the papers (metadata, AI disclosure) and, last, a manifest. The release gate opens: `ei book create --kind album` without `--no-release` makes a whole album. The package uploads nothing.

**Architecture:** Ports `AlbumCoverInterface` (paint a cover), `ReleaseEncoderInterface` (FLAC, 16-bit WAV, MP3 preview) and `AlbumToolVersionsInterface` (what ran). Adapters: `GradientAlbumCover` (Pillow), `FfmpegReleaseEncoder` and `ProcessAlbumToolVersions` (subprocesses). `ReleasePapers` builds the three documents. `AlbumArtworkStageExecutor` and `AlbumPackageStageExecutor` are the stages. The local runtime builds `CreateRun(album_release=True)`.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` (stage plan rows 14 and 15, milestone M18); `docs/research/mastering-for-streaming.md`

## Global Constraints

- Onion layering, one class per file, move_map entries per class; 100% branch coverage under the exact CI command.
- ffmpeg runs only as a subprocess through `ProcessRunnerInterface` with `ToolLimits` and an allow-listed environment.
- Tests inject fakes; no `monkeypatch.setattr` on production code.
- The manifest records git/tool versions, SHA-256s, QC, AI disclosure, voice credits and `human_listen_through: false`. **Nothing is uploaded.** Identifiers (UPC, ISRC, ISWC) are `null`, never invented.

## Review Focus

- A resumed run encodes only what is missing, never rewrites a stored file with other bytes (the store is write-once), and writes the manifest last: an album with a manifest is complete.
- A missing ffmpeg stops the stage before any file is made; a failed encode names the song and leaves no manifest.
- The manifest hashes what is in the store (masters, release, qc), not what the stage believes it wrote, and never lists itself.
- A song with no voice in `cast.json`, an unreadable `cast.json` or `qc/master_NN.json`, or a missing cover stops the stage and names the file.
- An install without Pillow starts a worker and fails only the `artwork` stage, with the way to install it.
- The 30-second preview of a song shorter than a minute is shorter than 30 seconds (profiles require 90 s or more).

## Rulings

- Ruling: the cover is a deterministic gradient from a SHA-256 of the title, palette and run id, with the title wrapped across it. The spec's "covers plugin API" is deferred; a plain cover is accepted by distributors and the docs tell the author they will probably replace it. The same run gives the same bytes, so a resume never conflicts with the write-once store.
- Ruling: Pillow is imported only when the runtime is wired (`_album_cover`), as the ACX cover is, so a worker without the `publishing` extra still starts. Without it the `artwork` stage fails with `STAGE_OUTPUT_INVALID` and the install command, not a new code (a new code needs a snapshot and a troubleshooting row; the existing code already means "a stage's tool could not make its output").
- Ruling: the encoder strips every input tag (`-map_metadata -1`), sets only the tags the stage names, and uses `-fflags +bitexact`, as the mix and master do after the M17 review.
- Ruling: the 16-bit WAV is dithered with `triangular_hp`; the 24-bit FLAC is the master as it is. The preview is the 30 s after second 30, with a 1 s fade each way, at 192 kbps. A short song's preview is shorter. Profiles require songs of 90 s or more, so the start is not clamped.
- Ruling: `metadata.json` carries the track `files` paths and the voice of each song; UPC, ISRC, ISWC, artist and label are `null`, the language is `en`, the release date is `null`.
- Ruling: `ai_disclosure.json` records lyrics, music, vocals and artwork as `ai_generated` and mixing and mastering as `automated`, with `human_listen_through: false` and a copyright note that says it is not legal advice. The cast stage's credit lines are carried in.
- Ruling: tool versions come from `<tool> --version` (first non-empty line of stdout, else stderr) for ffmpeg, LilyPond and FluidSynth; a tool that fails, is missing or prints nothing is `"unknown"`, so a version check never stops a release. DiffSinger is not listed (it has no version flag; its checkout is the user's).
- Ruling: the manifest hashes every name starting `masters/`, `release/` (not the manifest) or `qc/`, and embeds the `qc/*.json` records. It is stored last and an existing manifest short-circuits the stage.
- Ruling: the release gate opens in the local runtime only (`album_release=True`). `CreateRun`'s default stays closed, so the API, MCP, ACP and `ei run create` still refuse an album with a release: they run no tool preflight. Adding a `release` option to those contracts is a separate change.
- Ruling: the package stage is a release (the cast stage reads `"package" in run.plan.stages`), so `package` must stay in the plan.
- Ruling: no price. ffmpeg and Pillow are local CPU.
- Ruling: the toolchain test makes the master 65 s long. A 40 s master leaves 10 s after second 30, which is a correct short preview and the wrong thing to test.
- Ruling: the review found every MP3 preview was digital silence. `-ss 30 -t 30` after `-i` are output options, applied after the filter chain, so `afade=t=out:st=29` fell at second 29 of the song and zeroed everything the trim kept. The cut is now `atrim` inside the chain, ahead of the fades. The toolchain test only compared the file's size, which is the same for silence at a constant bit rate; it now decodes the preview with `volumedetect` and requires a level above -40 dB.
- Ruling: the QC records the manifest embeds are all read before anything is encoded, so a record that cannot be read fails the stage before the hours of encoding, not after. An encoder error other than `STAGE_OUTPUT_INVALID` (ffmpeg gone after the first check) keeps its own code.
- Ruling: the manifest records the package version, not a git commit. The commit of a checkout is the author's repository, not the package's, and the release is made from an installed package; the tool versions and SHA-256s identify the output. Recorded, not built.
- Deferred minors: ffmpeg without `libmp3lame` fails the `package` stage after the first two files of song 1 (a check at `locate` time would catch it sooner); a failed run is final, so a failure after the singing loses the run's later stages (the same for every stage, a `FailureClassifier` matter); the cover has no art or typography beyond the gradient and the title; the MP3 preview is not checked for its length by the stage (only by the toolchain test); the manifest does not list DiffSinger or the voicebank's checkpoint hashes; the first real singing run may change `sing` and so the QC records the manifest embeds.

## Tasks

- [x] `AlbumCoverInterface`, `GradientAlbumCover`, `AlbumArtworkStageExecutor`, tests first.
- [x] `ReleaseEncoderInterface`, `FfmpegReleaseEncoder`, `AlbumToolVersionsInterface`, `ProcessAlbumToolVersions`, tests first.
- [x] `ReleasePapers`, `AlbumPackageStageExecutor`, tests first.
- [x] Runtime wiring, the release gate, the Pillow fallback, move_map, docs, changelog.
- [x] A `toolchain` test with the real ffmpeg.
- [ ] Gates under the CI command, review, push, open the PR stacked on #315.
