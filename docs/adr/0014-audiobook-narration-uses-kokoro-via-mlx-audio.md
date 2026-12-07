# ADR 0014: Audiobook narration uses Kokoro-82M through mlx-audio

Status: accepted for the default narrator (Kokoro-82M through mlx-audio, built in `KokoroMlxNarrator`). The Kyutai fallback in the decision below is not built yet. Amended on 2026-12-07: the default engine
is now Kokoro-82M through kokoro-onnx; see the amendment at the end.

## Context

The pipeline ends in a KDP package (interiors, EPUB, covers, metadata). The natural next
output is an audiobook rendered locally on the maintainer's Apple Silicon Mac, with no paid
API. The research behind this decision is in
[`docs/research/open-source-tts-on-macos.md`](../research/open-source-tts-on-macos.md).

Constraints that decided it:

- The audio will be sold, so the model's weights and voices must allow commercial use.
- This repository is MIT. A copyleft engine (Piper is now GPL-3.0) can only run as an outside
  process, never as an imported dependency.
- The Mac has Apple Silicon. Engines without a Metal or Neural Engine path run on the CPU only.
- ACX, the route into Audible, prohibits unauthorized text-to-speech. Audiobooks from this
  pipeline go to stores that accept disclosed AI narration (Google Play Books, Kobo, Spotify).

## Decision

- Default narrator: **Kokoro-82M** (Apache-2.0 weights and voices) run through **mlx-audio**
  (MIT), model `mlx-community/Kokoro-82M-bf16`, with the mlx-audio version pinned.
- Fallback narrator for hosts without MLX (Linux CI, Intel Macs): **Kyutai Pocket TTS** (MIT
  code) on the CPU, limited to voices whose licences have been checked.
- Cloned or designed voices are out of scope for now; when they are needed, **Qwen3-TTS**
  (Apache-2.0) through mlx-audio is the planned engine.
- Rejected: XTTS v2 (non-commercial licence), Bark (unmaintained), Piper as a dependency
  (GPL-3.0), Chatterbox as the default (slower than real time on an M4).

Narration sits behind a `NarratorPort` in `interfaces/` with one adapter per engine in
`infrastructure/`, so the domain never imports an audio library.

## Consequences

- An audiobook stage needs an audio gate: reject a chapter with NaN samples, long silences, or
  a duration outside the expected words-per-minute band, and normalise loudness to the store's
  specification. This guards against a reported mlx-audio defect that produced silent Kokoro
  output.
- `listing.md` gains an AI-narration disclosure, and `docs/BOOKS_AND_KDP.md` must say that the
  audiobook is not for ACX.
- mlx-audio becomes an optional extra (for example `audio`), installable only on macOS arm64,
  so the core package and Linux CI are unaffected.
- Before this ADR is accepted: an A/B listening test of Kokoro against Pocket TTS on ten
  chapters of a real manuscript, with render times on the maintainer's Mac.

## Amendment of 2026-12-07: the default engine is kokoro-onnx

Recorded on 2026-12-07 to match what is built. The decision above is left as written.

- **The default narrator is Kokoro-82M through kokoro-onnx** (`KokoroOnnxNarrator`), installed by the `audiobook` extra
  on any platform. It is chosen when `EI_NARRATOR` is unset, `auto` or `kokoro-onnx`.
- **mlx-audio is opt-in.** `EI_NARRATOR=kokoro` selects the same model through mlx-audio (`KokoroMlxNarrator`, the
  `audio` extra, Apple Silicon only). `none`, `off`, `false`, `0` or `no` turns narration off.
- **The Kyutai Pocket TTS fallback is not built.**
- **The port is `NarratorInterface`** in `interfaces/`, not `NarratorPort`; the adapters are in
  `infrastructure/narration/`.
