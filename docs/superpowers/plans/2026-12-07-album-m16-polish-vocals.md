# Album Kind, M16 Vocal Checks and Polish Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md). Spike A has since run: 0 of 30 ACE-Step tries passed, so polish via ACE-Step is deferred and no polish engine ships.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** The `polish_vocals` stage re-renders each sung guide with a polish engine and keeps the take only if it passes the vocal checks (ADR 0021), recording the outcome in `qc/polish_NN.json`. Registered; unreachable from a run until M18.

**Architecture:** `VocalGate` is a pure judge of a take against the score and the guide (`PitchTrack`, `VocalMeasure`, `VocalVerdict` are its models). `VocalPolishInterface` and `VocalMeasurerInterface` are the ports; `CommandVocalPolish` and `CommandVocalMeasurer` run programs the user names, in scratch folders. `AlbumPolishVocalsStageExecutor` locates the tools, reads every guide and score, prices the seconds, then polishes, measures, judges and stores.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` (stage plan row 11, vocal QC row, ports and adapters, M16); `docs/adr/0021-vocals-are-sung-by-diffsinger-and-polished-only-if-qc-passes.md`.

## Global Constraints

- Onion layering, one class per file, two `move_map.toml` entries per class; 100% branch coverage under the exact CI command.
- Engines run only as subprocesses with limits and an allow-listed environment; nothing is imported.
- Tests inject fakes; no `monkeypatch.setattr` on production code.

## Review Focus

- A take is stored only when all three checks pass; every failed check is in the record's reasons.
- An engine that fails, a checks program that fails or prints rubbish, and a take that fails the gate all keep the guide and do not stop the run.
- A set-but-missing tool stops the stage before any guide is read or any seconds are priced; an unset engine records `kept guide` for each song and spends nothing.
- The record is stored last (it marks a song done), and a song with a record is not polished or priced again.
- Pricing rounds up and stops for consent before the first song.

## Rulings

- Ruling: the spec's three analysis ports (pitch tracker, lyric transcriber, speaker embedding) are one port, `VocalMeasurerInterface`, because the spec gives them one environment (`EI_VOCAL_QC_PYTHON`) and a take is always measured by all three. One program prints all three measures as JSON.
- Ruling: the adapters run programs the user names (`EI_VOCAL_POLISH`, `EI_VOCAL_QC`) under a contract of this package's own, in place of the spec's `EI_ACESTEP_HOME/PYTHON` and `EI_VOCAL_QC_PYTHON` with helper scripts. Nothing here knows ACE-Step's, torchcrepe's or Whisper's command line or API, the Spike A that would measure them has not run (`docs/research/album-spike-a-vocal-chain.md` holds only its questions), and a guessed one is worse than a documented contract. The spike writes the first programs. Cost if wrong: one more layer between a user and a working polish.
- Ruling: the limits are ADR 0021's (85% within 50 cents, WER at most 15%). The voice-drift limit is a first guess, a cosine distance of 0.25, and is a class constant for the spike to set.
- Ruling: a note's pitch is the median of the pitched frames in the middle 60% of its span, so onsets and scoops do not count; a note with no pitched frame is a miss.
- Ruling: `qc/polish_NN.json` is the done marker and is written even when the guide is kept, so a resume never polishes (or pays for) a song twice. The polished WAV exists only when the take passed.
- Ruling: polish and the checks failing never stop the run (ADR 0021: losing the polish costs realism, not correctness); a missing tool does, because the user set it and it is wrong. Polish is optional: `EI_VOCAL_POLISH` unset keeps every guide.
- Ruling: the price is the sing stage's `EI_RENDER_MICRO_USD_PER_SECOND`, applied to the song's score seconds.
- Ruling: one new error code, `VOCAL_TOOL_NOT_FOUND` (500). The preflight does not locate the polish tools: they are optional, and a missing one is found by the stage before anything is read or priced.
- Ruling: the review found a polish or checks program past its limits (`BookBuildError`) or not runnable (`OSError`) would stop the run: the adapters now turn both into a failed polish or a checks error. A run that stored a take and stopped before its record judges that stored take on the resume, and does not polish again (the write-once store would refuse a different take). The gate scales the voices before the cosine, writes its checks so a NaN fails, and a pitch track's step is at least a microsecond; whole numbers too big for a float are refused. Word matching reads a curly apostrophe as a straight one and keeps digits.
- Deferred minors: a hyphenated lyric word counts as one word against several heard; an unbounded stdout from the checks program is buffered whole; the ceiling of a price can overcharge a micro-dollar on float noise (as in the sing stage); the polished WAV may exist while the record says not polished, so the mix must read the record; the polished take is not checked against the score's length; the guide is measured again for every polish (a resume re-measures it); the seed is 32 bits.

## Tasks

- [x] `PitchTrack`, `VocalMeasure`, `VocalVerdict`, `VocalGate`, tests first.
- [x] Ports, `AlbumPolishVocalsStageExecutor`, tests first.
- [x] `CommandVocalPolish`, `CommandVocalMeasurer`, runtime wiring, error code, docs, snapshots, registration, changelog.
- [ ] Gates under the CI command, review, push, open the PR stacked on #313.
