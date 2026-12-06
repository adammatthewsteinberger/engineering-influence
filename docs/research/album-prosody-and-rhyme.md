# Lyric prosody, stress and rhyme for the album kind

BLUF: stress-to-beat matching is a *relative* rule, not an absolute one, so the checks score it as a warning that
tolerates anticipation. Rhyme and meter are counted by code, never judged by a model. Source dates: retrieved 2026-12-06.

## What the checks rely on

| Claim | Source (tier) | How the code uses it |
|---|---|---|
| Stress in text setting is matched relatively: a stressed syllable should sit on a stronger beat than its unstressed neighbours | Hayes & Kaun 1996, <https://www.brucehayes.org/papers/HayesAndKaunMetrics1996.pdf>, retrieved 2026-12-06 (peer-reviewed) | prosody check compares neighbours, not absolute beat slots |
| Function words are usually destressed in sung English | Rock Corpus lyric-stress notes, <https://rockcorpus.midside.com/lyrics_stress.html>, retrieved 2026-12-06 (secondary, corpus study) | `SyllableStress` forces function words to stress 0 |
| Pattison's rhyme families and their stability order | <https://www.patpattison.com/perfect-match>, retrieved 2026-12-06 (secondary, practitioner) | `RhymeClassifier` types and section-stability warning |
| `pronouncing` finds rhyming parts from the *last stressed* vowel and treats secondary stress as primary | <https://pronouncing.readthedocs.io/en/latest/_modules/pronouncing.html>, retrieved 2026-12-06 (primary, source code) | we reimplement the key from the last *primary*-stressed vowel |
| CMUdict data is unrestricted; the PyPI `cmudict` package is GPL-3 | <https://github.com/cmusphinx/cmudict> and <https://pypi.org/project/cmudict/>, retrieved 2026-12-06 (primary) | vendor the data, never import the package (ADR 0020) |

## Findings carried without a verified link

These came from the research pass and are recorded by author and year. The link was not kept, so re-check before
quoting them outside this repo.

- Content words land on strong beats about 80.8% of the time (Liao 2024). The check warns below 60%, a deliberately loose floor.
- ReLyMe-style rules: pause at sentence end, no rests inside a word.
- TeleMelody phrase-final durations of about 1.74, 8.54 and 10.34 sixteenths; the check warns when the phrase-final to mid ratio falls under about 2.5.
- No language model should judge rhyme or meter (Plecháč 2026); counting is deterministic.
- Title in the first or last chorus line; vocal entry within about 5 s (Léveillé Gauvin); song length 2:30 to 3:30 for pop.

## Honest limits

Thresholds above are starting values to tune against the M0 spike, not settled constants. Style rules are
profile-weighted warnings; only physics (range, count of syllables) blocks.
