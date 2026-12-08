# Album Kind, M8 Score Writers Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** Turn a `Score` into the four files later stages read: LilyPond source, MusicXML, a Standard MIDI File and a DiffSinger `.ds` script, all as pure functions of the score.

**Architecture:** Five small services do the shared work (`PitchSpeller`, `NoteSplitter`, `WordGrouper`, `WordPhonemes`) and four writers use them (`LilyPondSource`, `MusicXmlWriter`, `MidiWriter`, `DiffSingerScript`). Nothing here runs a tool or touches a disk; engraving, rendering and writing files are M13 to M15. `NotePiece` (a model) is one written note or rest after the splitter has cut it at barlines and into standard lengths.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` ("Ports and adapters", pure writers)

## Global Constraints

- Onion layering, one class per file, two `move_map.toml` entries per class; 100% branch coverage under the exact CI command.
- Writers never import a GPL library (ADR 0020); LilyPond text is written directly, never through `musicxml2ly`.
- Output is deterministic: no timestamps, no random numbers.

## Review Focus

- A note that crosses a barline, or whose length is not one written note value, must come out as tied pieces that add up to the same ticks.
- A flat key spells black keys with flats (`Bb`, not `A#`) in LilyPond and MusicXML.
- A word the dictionary does not know, a phoneme the bank map lacks and a length off the 30-tick grid must fail with `SCORE_UNWRITABLE` naming the cause, not write a wrong file.
- Quotes, backslashes and `&` in the title or lyrics must not break LilyPond or XML.
- A held syllable (several notes, one syllable) is a slur and an extender in the engraving and `note_slur = 1` in the `.ds`.

## Rulings

- Ruling: Spikes A and B were never run, so the `.ds` shape and the engraver behaviour are not confirmed against a real engine. The `.ds` uses the field names of DiffSinger's variance format as recalled (`offset`, `text`, `ph_seq`, `ph_num`, `note_seq`, `note_dur`, `note_slur`; no `ph_dur`, the model predicts it). Its `ph_num` counts each syllable's onset, vowel and coda together; a review recalled that DiffSinger instead starts each ph_num word at a vowel or `SP`, and neither was confirmed, so M15 must check it against a real engine before a bank sings. Goldens pin our output only. The LilyPond golden and a flat-key score were compiled by hand with a local LilyPond 2.26.0 (the file says `\version "2.24.0"`); the MusicXML was checked for well-formedness only, not against the schema or loaded into an engraver. A `toolchain` test belongs to M13.
- Ruling: a rest inside a word, or before a held note, raises `SCORE_UNWRITABLE` in the `.ds` writer (M5 already blocks a rest inside a word). A chord off the 30-tick grid stops LilyPond only; MusicXML and MIDI accept it.
- Ruling: the ARPAbet to bank phoneme map is a constructor argument of `DiffSingerScript`, not data in the catalog, because no bank's phoneme set has been verified. M15 supplies real maps.
- Ruling: lengths must be a multiple of 30 ticks (a 64th note). Triplets and finer lengths are refused, not rounded, so a tune is never silently changed.
- Ruling: no beat-boundary splitting (a half note may start on beat 2) and no tuplets, double dots or beaming control; they are engraver polish.
- Ruling: the MIDI chord track holds chord names as marker events only. Voicings and drums are `arrange` (M14).
- Ruling: `Humanizer` is `arrange` (M14), not here; the writers are exact.
- Ruling: one clef (treble, no octave mark) and one voice part; a male voice sounds an octave lower, which a later engraving option can mark.
- Ruling: the golden song is the first phrase of *Amazing Grace* (public-domain words, John Newton 1779; New Britain tune), written with a two-beat rest before the pickup because `Score` has no pickup bar.

## Tasks

- [ ] `NotePiece`, `PitchSpeller`, `NoteSplitter`, `WordGrouper`, tests first.
- [ ] `MidiWriter`, `MusicXmlWriter`, `LilyPondSource`; compile the golden with LilyPond and `xmllint`.
- [ ] `WordPhonemes`, `DiffSingerScript`.
- [ ] Register classes and `SCORE_UNWRITABLE`; changelog fragment.
- [ ] Gates under the CI command, `-m distribution`, review, push, open the PR stacked on #305.
