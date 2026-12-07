# Album Kind, M5 Score Parsers and Checks Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** Turn a model's harmony and melody replies into one validated `Score`, and check that score for prosody, range, harmony and form with no model in the loop.

**Architecture:** `models/music` gains `FormSection`, `ChordSpan`, `Harmony` and `Score`, and `Syllable` gains `starts_word` and `ends_line`. `services` gains three readers and parsers (`JsonObjectReader`, `SectionLabelReader`, `HarmonyParser`, `MelodyParser`), `ScoreAssembler`, `MetricGrid` and four checkers that return `tuple[QualityIssue, ...]` like `LyricChecker`. Nothing is wired to a stage yet.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` ("Deterministic checks")

## Global Constraints

- Onion layering and one class per file with an `interfaces/` sibling; two `scripts/refactor/move_map.toml` entries per class; no loose functions.
- 100% branch coverage under the exact CI command: `pytest --cov --cov-branch --cov-fail-under=100 -n auto`.
- A new error code needs the source, the contract snapshot, `docs/INTERACTIONS.md`, `docs/TROUBLESHOOTING.md` and the `USER_FACING` set.

## Review Focus

- A held note (`syllable: null`) must belong to the syllable before it, and a melody that skips, repeats or reorders a syllable is `SCORE_LYRIC_MISMATCH`.
- A note one subdivision before a beat counts as on that beat only when no note is struck on the beat.
- A rest inside a word blocks; a rest between words or lines does not.
- A voice with a safe range narrower than the melody's tessitura warns and never blocks; only the hard range blocks.
- A one-note score, a chorus with no notes, and a song with no chorus must not crash any check.

## Rulings

- Ruling: `Measure` is not built. Bars come from `TimeSignature.ticks_per_bar`, and `Score` validates that nothing runs past the last bar. A model of one bar would hold nothing the score does not already know.
- Ruling: the spec's `Tessitura` model is a private calculation in `RangeChecker`, and the safe range stands in for the comfort band. Passaggio, belt ceiling and vowel data arrive with the voice bank (M7).
- Ruling: "cadence vs punctuation" is left out, because the lyric model keeps no punctuation. "Album sequence" belongs to the tracklist parser (M10).
- Ruling: limits the spec does not give are mine: in-word inversions block at two or more and over 25% of contrasting pairs; across-word inversions warn at three or more and over 40%; chord tones on at least 60% of strong-beat notes; at most two borrowed chords; a breath is a rest of a sixteenth note or more, and lines run together when over half lack one. Limits the spec gives (60% content words, 2.5x phrase-final, 5 to 7 semitone hook, 4 semitone mean interval, pop length and first-chorus bands, 5 s entry) are used as written. All of them move to genre profiles in M6.
- Ruling: `SectionLabelReader` and `JsonObjectReader` are extracted so the lyric, harmony and melody parsers share one implementation; `LyricSheetParser` now takes them in its constructor.
- Ruling: `SCORE_INVALID` is added beside the spec's `SCORE_LYRIC_MISMATCH` so a repair prompt can tell "wrong syllables" from "notes overlap".

## Tasks

- [x] Models and `Syllable` flags, tests first.
- [x] `MetricGrid`, readers, `HarmonyParser`, `MelodyParser`, `ScoreAssembler`, tests first.
- [x] `ProsodyChecker`, `RangeChecker`, `HarmonyChecker`, `FormChecker`, tests first.
- [x] Register classes and error codes; add the changelog fragment.
- [ ] Gates under the CI command, fresh-context review, push, open the PR stacked on #302.
