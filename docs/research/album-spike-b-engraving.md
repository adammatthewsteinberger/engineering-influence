# Spike B: which engraver draws the lead sheet?

Status: brief (throwaway; results appended below)

**Question.** Which of LilyPond 2.24, LilyPond 2.26 and Verovio handles each feature a lead sheet needs, and how is each installed on Debian stable and on arm64 Linux?

**Method.** Hand-build one lead sheet in each, with chord names, syllable hyphens and extenders, multiple verses, and
repeats with endings. Record a feature-by-engraver table and the install steps. LilyPond is run as a subprocess only (ADR 0020).

**Pass bar.** One engraver produces a correct PDF and one produces an SVG preview, both from the same score data.

## Results

(not run)
