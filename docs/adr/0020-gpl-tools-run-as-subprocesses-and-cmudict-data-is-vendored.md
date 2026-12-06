# ADR 0020: GPL tools run as subprocesses, and CMUdict data is vendored

Status: accepted

## Context

This repository is MIT. The best tools for engraving, synthesis and mastering are GPL-3 (LilyPond, MuseScore, pedalboard,
matchering, DawDreamer, phonemizer, espeak-ng, abjad), and the PyPI `cmudict` package is GPL-3 although the dictionary
data it wraps is unrestricted. Sources: `docs/research/album-prosody-and-rhyme.md` and the licence table in `docs/research/gpl-tool-licences.md`.

## Decision

- GPL tools are used only as external programs through `ProcessRunnerInterface`, never imported into this package.
- The architecture rule `gpl_library_imports_anywhere` fails the build when any file under `src/` imports `cmudict`,
  `pronouncing`, `pedalboard`, `matchering`, `dawdreamer`, `phonemizer`, `abjad`, `ly`, `mingus` or `espeakng`, in any
  layer, in every `.py` file including `__init__.py`, and even under `TYPE_CHECKING`. It matches the top-level module name
  only. It reads import statements, so a dynamic `importlib.import_module("cmudict")` is not caught; review catches that.
  `pronouncing` is banned because it depends on the GPL `cmudict` package, not because it is GPL itself.
- The CMUdict data from the cmusphinx repository is vendored under `assets/` with its notice. Syllable counting, stress and
  rhyme keys are reimplemented here (rhyme keys start at the last *primary*-stressed vowel).
- `music21` and `pyloudnorm` are allowed in the `test` extra only. `g2p_en` is skipped because it downloads data at import.
- Allowed imports: `verovio` (LGPL wheel) and `numpy`.

## Consequences

- A contributor who reaches for a banned library gets a failing test that names the rule.
- Images that ship a GPL binary carry its licence text and a source offer.
- This is a licensing position, not legal advice; the rule is the enforced part.
