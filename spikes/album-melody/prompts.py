"""Draft prompt chain for Spike 0: lyrics -> harmony -> melody -> (one) repair.
These mimic the planned album_lyrics_song / album_harmony_song / album_melody_song / album_score_repair templates."""

LYRICS = """You are writing the lyrics for ONE song.
Genre: {genre}. Premise: {premise}. The lead voice is {voice}.
Write JSON only (no prose, no code fence) to the file {path}:
{{"title": str, "sections": {{"<id>": {{"lines": [str, ...]}}, ...}}}}
Rules:
- Section ids are lowercase and may be: verse1, verse2, prechorus, chorus, bridge. Write each unique section ONCE; repeats are handled by the form later.
- Include at least verse1, chorus and one more of verse2/bridge. 4 lines per section, 5-9 syllables per line, singable.
- EVERY word is hyphenated into its syllables, words separated by spaces, lines are plain strings: "mid-night in the kitch-en light". One-syllable words have no hyphen. No punctuation inside words other than apostrophes (don't, I'm).
- The title must appear in the first line or the last line of the chorus.
- Use plain, concrete, singable English; avoid cliche AI phrases."""

HARMONY = """You are writing the harmony for ONE song. Read the lyrics in {lyrics_path} first.
Genre: {genre}. Write JSON only (no prose, no code fence) to {path}:
{{"key": "G major", "meter": "4/4", "bpm": int, "form": [section ids in song order, repeats allowed],
  "sections": {{"<id>": {{"bars": int, "chords": [one string per bar]}}}}}}
Rules:
- Define a section for every id in the lyrics AND for any intro/outro/instrumental you want ("intro", "outro", "solo" etc. have chords but no lyrics).
- "chords" has EXACTLY "bars" entries, one per bar. A bar may hold two chords separated by a space ("G D"), each lasting half the bar.
- Chord symbols: root A-G with optional #/b, quality from: (none) m 7 maj7 m7 sus2 sus4 dim aug 6 add9 9, optional /bass (e.g. "C", "Am7", "D/F#").
- Fit the lyrics: a 4-line section of 6-9 syllables per line usually takes 8 or 16 bars in 4/4; choose bars so the melody can fit every syllable.
- Pick bpm and form so the whole song lasts between 2:15 and 4:00 once every section in the form is played (seconds = total bars * beats per bar * 60 / bpm)."""

MELODY = """You are composing the vocal melody for ONE song. Read {lyrics_path} and {harmony_path} first.
Lead voice: {voice} (singable pitches: {range_text}). Write JSON only (no prose, no code fence) to {path}:
{{"sections": {{"<lyric section id>": {{"notes": [["G4", 0.0, 1.0, 0], ...]}}}}}}
Each note is [pitch, start_beat, duration_beats, syllable_index]:
- pitch is scientific pitch notation like "C4", "F#4", "Bb3" (middle C = C4).
- start_beat counts quarter-note beats from the start of the section (bar 1 starts at 0; in 4/4 bar 2 starts at 4.0).
- syllable_index counts the lyric syllables of that section in order from 0, going through its lines top to bottom (a hyphenated word like "kitch-en" is 2 syllables). Every syllable must get at least one note. Notes appear in time order; syllable_index never decreases.
- Notes must not overlap and must stay inside the section (bars * beats per bar).
- No rests inside a word: consecutive syllables of one word must have no gap between them. Rests between words and at line ends are fine.
- Make a real melody that fits the chords (chord tones on strong beats, stepwise motion with some leaps, a clear contour, the chorus higher and catchier). Put important words on strong beats.
- Write a melody for every section that has lyrics. Do not write sections without lyrics."""

REPAIR = """A deterministic checker found problems in one song's files. Fix them and rewrite the files that need changing
(you may rewrite lyrics, harmony and/or melody JSON in place, keeping the same formats and rules as before).
Song directory: {song_dir}. Voice: {voice} (singable pitches: {range_text}).
Checker findings (blocking; fix every one):
{findings}
Make the smallest edits that fix them. Do not change the premise. Write JSON only to the files; no prose."""
