# ADR 0021: Vocals are sung by DiffSinger and polished only if the checks pass

Status: accepted. Amended 2026-12-07: see the amendment at the end.

## Context

A release-grade vocal needs the exact notes and words of the score, and a realistic voice. A singing-voice model that
reads a score follows the notes; a song-generation model sounds better but may drift from the notes, the words or the
voice. The user chose a hybrid with automatic checks and no human review pause.

## Decision

- **DiffSinger** sings the score from `.ds` files written from `score/song_NN.json`. This take is the guide and the fallback.
- **ACE-Step 1.5** cover mode may re-render the guide for polish. Its result replaces the guide only if all checks pass:
  at least 85% of notes within 50 cents of the score, Whisper word error rate at most 15%, and speaker-embedding drift
  within a limit against the guide. Otherwise the run keeps the DiffSinger take and records why in `qc/polish_NN.json` (`qc/vocal_NN.json` records the DiffSinger take).
- Spike A must show the gate is satisfiable (at least 85% within 50 cents and WER at most 15% in at least 70% of tries over
  10 songs and 3 seeds); if not, polish is deferred and the guide ships.
- Each engine runs in its own virtual environment with a pinned commit, started through the process runner. Checkpoints
  carry a sha256; an unpinned checkpoint is refused, because torch checkpoints are pickles.
- Render stages price their pending seconds and raise the spend-consent error before rendering, as the video stage does.

## Consequences

- The release never depends on the polish engine; losing it costs realism, not correctness.
- GPU engines are host-run (Apple Silicon) or a separate worker, not part of the base image.

## Amendment (2026-12-07)

What shipped differs from the decision above. Current behaviour is in [ALBUMS.md](../ALBUMS.md).

- **Spike A failed the gate**: 0 of 30 ACE-Step 1.5 cover tries passed ([the results](../research/album-spike-a-vocal-chain.md)).
  Polish is deferred and the DiffSinger take is the vocal. No polish engine ships; the `polish_vocals` stage runs only a
  program the user names in `EI_VOCAL_POLISH`, with a checks program in `EI_VOCAL_QC`.
- **The drift limit of 0.25 is a first guess.** Spike A's covers drifted 0.11 to 0.29 from their guide.
- **Checkpoints are recorded, not checked.** The catalog refuses a checkpoint listed without a sha256, but the singer does
  not compare the files against those hashes, and no shipped bank lists a checkpoint.
- **Engine commits are not pinned.** DiffSinger runs from whatever checkout `EI_DIFFSINGER_HOME` names.
- **The catalog's banks are ONNX, so a second singer ships.** All four free banks ship as ONNX models for OpenUtau, which
  `infer.py` cannot load. `EI_SINGER=onnx` sings them with a renderer the package ships and runs with an interpreter
  the user names (`EI_SINGER_PYTHON`, which needs onnxruntime), as Spike A did. It predicts the pitch curve's variance
  (energy, breathiness, voicing, tension) from the bank's own variance model but times the phones itself: onsets before
  the note, codas at the end of the syllable. DiffSinger stays the default.
