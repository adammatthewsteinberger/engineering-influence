# Spike 0: can a language model write checkable melodies?

Status: brief (throwaway; results are appended below by the session that runs it)

**Question.** Does the draft harmony-then-melody prompt chain produce scores that pass the planned blocking checks often enough to build on?

**Method.** Generate 20 songs across at least four genres. Validate each with a prototype of the checks in
`docs/superpowers/specs/2026-12-06-album-design.md` (syllable count, rest inside a word, range, chord parse, form length).
Record first-pass and post-repair (one repair call) pass rates. Listen to five.

**Pass bar.** At least 70% of songs pass every blocking check after one repair. Below that, melody switches to a
constrained search (chord tones on strong beats, stress-aware rhythm) with the model supplying only contour.

**Rules.** Code lives outside `src/`. Keeping any of it is a new request.

## Results

(not run)
