# Spike 0: can a language model write checkable melodies?

Status: run 2026-12-06 (throwaway); results below

**Question.** Does the draft harmony-then-melody prompt chain produce scores that pass the planned blocking checks often enough to build on?

**Method.** Generate 20 songs across at least four genres. Validate each with a prototype of the checks in
`docs/superpowers/specs/2026-12-06-album-design.md` (syllable count, rest inside a word, range, chord parse, form length).
Record first-pass and post-repair (one repair call) pass rates. Listen to five.

**Pass bar.** At least 70% of songs pass every blocking check after one repair. Below that, melody switches to a
constrained search (chord tones on strong beats, stress-aware rhythm) with the model supplying only contour.

**Rules.** Code lives outside `src/`. Keeping any of it is a new request.

## Results

Run 2026-12-06. Code and raw outputs: `spikes/album-melody/` (`checks.py` prototype checks, `prompts.py` draft templates,
`runs/first/` and `runs/repaired/` per-song JSON, `_report.json` per run, `midi/` ten renders).

**Verdict: the pass bar is met (40/40 after one repair; 36/40 = 90% first pass). Keep the LLM-writes-the-melody design for the
blocking checks as specified; do not switch to constrained search on this evidence.** Read the caveats before leaning on it.

### Setup (and what differs from the brief)

- **No API key was configured** (`ANTHROPIC_API_KEY` unset, `anthropic` not installed), so generation used ten subagents
  (Claude), one per genre, not the SDK. Each wrote lyrics, then harmony, then melody for 4 songs from the draft templates,
  told not to validate or iterate. Three of them batched stages (pop wrote a song's three files in one message; hymn wrote
  all lyrics, then all harmony, then all melody), so the chain was not three isolated calls. Subagents also saw the same
  rules the checks enforce, as the real prompts will. A real run through `CallModel` would be cleaner.
- 40 songs, 10 genres x 4 (pop, rock, indie folk, hymn/worship, R&B/soul; EDM, metal, jazz, country and rap added in later batches at the user's request, same method), two voices (baritone A2-G4, feminine F3-A5, hard
  ranges), premises in `data/songs.json`.
- The repair call was one fresh subagent per failing song, given only the checker findings.
- Checks prototyped: syllable count (every lyric syllable gets a note, in order; each hyphenated word's syllable count must
  be in CMUdict's variants, data from cmusphinx, not the GPL package), no rest inside a word, notes within the voice's
  hard range, chord symbols parse and one entry per bar, expanded form 1:30-6:00. Warnings (not gating): safe range,
  chord tones on strong beats (<60%), words not in CMUdict. Not prototyped: stress inversion, tessitura, passaggio, cadence,
  rhyme (those are the unproven part of M5).

### Pass rates (all blocking checks)

| Genre | Songs | First pass | After one repair |
|---|---|---|---|
| pop | 4 | 4/4 | 4/4 |
| rock | 4 | 3/4 | 4/4 |
| indie folk | 4 | 4/4 | 4/4 |
| hymn/worship | 4 | 4/4 | 4/4 |
| R&B/soul | 4 | 3/4 | 4/4 |
| EDM (added) | 4 | 3/4 | 4/4 |
| metal (added) | 4 | 4/4 | 4/4 |
| jazz (added) | 4 | 4/4 | 4/4 |
| country (added) | 4 | 3/4 | 4/4 |
| rap (added) | 4 | 4/4 | 4/4 |
| **Total** | **40** | **36/40 (90%)** | **40/40 (100%)** |

### Failures (only four, all first pass)

1. `rock_1`: **syllable count.** Lyric hyphenation wrote "tired" as one syllable; CMUdict says 2. Repair swapped the word for
   "worn". This is the classic LLM weakness (words with variable syllable counts) and it is only catchable by a dictionary,
   which confirms the deterministic check earns its place.
2. `rnb_soul_2`: **syllable count.** Verse 2's melody was a copy of verse 1's 32-syllable alignment but the lyric has
   30 syllables, so notes pointed at syllables 30 and 31. Repair rewrote the melody as 30 notes. Copy-paste of a repeated
   section's alignment is the likely general failure (it recurred in `country_3`).

3. `edm_1`: **syllable count.** The verse 1 melody covered 27 of the lyric's 28 syllables (last syllable unmapped). Repair
   shortened the last note and added one.

4. `country_3`: **syllable count.** Same copy-paste bug as `rnb_soul_2`: verse 2 reused verse 1's 30-syllable melody for a
   29-syllable lyric. Repair merged the last two notes.

Zero failures in word rests, range (hard), chord parsing, bar counts, form length (all songs 2:22-3:33; EDM and metal 2:25-2:37; shortest 2:20, longest 3:33). No overlaps or
out-of-bounds notes either.

### Warnings (do not gate) in the first pass

23 of 40 songs had at least one warning, nearly all **outside the safe range**: notes at MIDI 65-67 (F4-G4) for the
baritone. Worst: `rock_1` 13, `rnb_soul_4` 12, `rock_3` 10. The model respects the hard limit it was told and drifts to its
top edge, so the safe range / tessitura check must be a warning with repair feedback, as the spec has it. No chord-tone
warnings fired. A few compound words ("glasswalled", "timeclock") and **elided spellings the EDM songs used ("evry", "evrything", "evryone") were not in CMUdict**, so
their syllable counts went unchecked; an unknown word is a hole in the blocking check, not just a warning, and the model
will invent spellings for sung elisions. Handle by normalising or rejecting them in the checker. the real checker needs a
tokenizer/unknown-word policy.

### Musical shape (stats.py, descriptive)

Over the first 20 songs: mean absolute interval 2.65 semitones, 52% of intervals are steps (<=2 st), 10% repeated notes,
chorus mean pitch higher than verse in 20/20 songs (avg +3.4 st), largest leap 5-11 st. EDM (mean interval 2.2-3.1,
10-13% repeated notes) and metal (2.6-3.4, 3-5% repeats, largest leap 10) look no different from the rest; EDM and metal
melodies were not written in genre idiom (no riffs, drops or growls), just the same sung line over chords. Jazz and
country are the most stepwise (step share 0.69-0.85, mean interval ~2.1), with the lowest leaps; I did not inspect whether
the jazz harmony is actually jazz (extensions, ii-V-I) versus triads, and the checks would not distinguish it.
**Rap is a weak test:** the templates ask for a pitched melody, and the rap agent used one identical skeleton for all four
songs (same form, same 7/8/7/8 verse lengths, one melody pattern transposed; 37% repeated notes, identical stats per
song). Passing says the checks accept a narrow near-spoken line, not that the model can write rap flow; real rap needs
rhythm-only notation, which the planned `Score` model does not have. Folk/hymn/rock/soul are stepwise (0.55-0.78 step share);
indie folk and pop leap more (0.16-0.40). That is plausible singable contour; it says nothing about prosody quality.

### Listening

**Not done.** No synth is installed (no FluidSynth/TiMidity; no sandbox route to install one), and the model cannot audition
audio. `midi/` holds ten renders (pop_1, rock_2, indie_folk_2, hymn_worship_3, rnb_soul_2, edm_2, metal_2, jazz_2, country_1, rap_1: vocal oohs + pad + bass, from the
repaired scores) for a human to open. Treat "do they sound good" as open.

### Caveats

- The blocking checks are mostly **structural**. A 100% pass shows the model can emit a well-formed, aligned, in-range,
  chordally valid score, not that the text setting is good (stress on strong beats, natural phrasing, hooky chorus). The
  prosody and rhyme checks in the spec were not tested and will fail more often.
- The checker and the prompt share a spec, and the same family of model wrote both the songs and the repairs: optimistic.
- n=40, 10 genres, one model family; four failures is too few to extrapolate a failure rate by genre.
- One repair subagent (rnb_soul_2) tried to run code despite the instruction; the sandbox denied it and it used the Edit tool.

### Recommendation

1. Proceed with the harmony-then-melody LLM chain (M2+). Budget one repair call; all four observed failures were mechanical and
   fixed in one call.
2. Keep the CMUdict syllable check blocking: it caught the one lyric error a format check cannot.
3. Make the repair prompt include the failing section's syllable list, since the copy-pasted alignment bug is cheap to
   prevent; make safe-range and tessitura warnings feed the repair call.
4. Before committing to the lyrics/prosody milestone, run a **second spike** with the stress-vs-beat prosody check and a
   human listen; that, not the structural checks, is where the constrained-search fallback may still be needed.
