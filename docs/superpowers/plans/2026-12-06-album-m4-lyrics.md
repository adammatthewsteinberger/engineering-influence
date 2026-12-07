# Album Kind, M4 Lyric Parser and Checker Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** Read the lyrics a model writes and check them with rules and the dictionary, so M11's `lyrics` stage can redraft once with findings.

**Architecture:** Four frozen models (`LyricWord`, `LyricLine`, `LyricSection`, `LyricSheet`), a `LyricSheetParser` (model reply to sheet), a `RhymeSchemeFinder` (line endings to letters), and a `LyricChecker` returning `QualityIssue`s with stage `lyrics`. All sit on the M3 services; no adapter is imported by a service.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` ("Deterministic checks", Lyrics row)

## Global Constraints

- No model judges rhyme or meter. 100% branch coverage; ruff, mypy `--strict`, `lint-imports` clean.
- Blocking: unparseable reply, title not in the first or last line of a chorus, a known word split into a syllable count the dictionary does not allow. Everything else warns.

## Rulings

- Ruling (format): the model writes `{"title", "sections": [{"label", "lines"}]}` and marks syllables with a hyphen inside a word (`wa-ter`). The check compares that split with every dictionary pronunciation of the joined word. A hyphenated real compound (`mother-in-law`) is therefore read as syllables; it is unknown to the dictionary, so it only warns.
- Ruling (numerals): a token with digits and no letters is refused by the parser, because a numeral has no syllable count the dictionary can confirm. The M11 prompt will say to write numbers as words.
- Ruling (lists): the AI-tell words and stock rhymes are short `ClassVar`s here. The spec puts them in a data file with the genre profiles; that move is M6's, and it will not change the codes.
- Ruling (no-rhyme): only sections of four or more lines whose endings are all known are flagged, so a hymn or a spoken bridge with unknown words is not.
- Ruling (title): matched by whole words on letters only, ignoring case, punctuation, digits and a trailing `(Reprise)`, so `Don't Stop`, `Heart-Shaped Box` and `24 Hours` all match their sung lines. A title with no letters is not checked.
- Ruling (parser leniency): em dashes, ellipses, underscores and quote marks split or are stripped; `Verse 1`, `Chorus (x2)`, `Outro/Fade` and `Hook` are read as labels; blank lines are stanza breaks. Trailing commas in the JSON and braces in surrounding prose are still refused.
- Deferred (from the fresh review): the dictionary lists one syllable count for words singers split two ways (`re-al`, `di-a-mond`, `cho-co-late`, `ev-en-ing`, `tired`), so a correct split of those blocks the song. Cost: one redraft. If it bites in the M11 runs, an exception list or a warning for words with a short-form variant is the fix.

## Review Focus

- Reply wrapped in a code fence or prose; curly quotes and em dashes inside lines; empty or non-text lines; unknown section labels.
- `fire` as `fi-re` or `fire`; `everyone` as `ev-ry-one`: both counts accepted.
- A song with no chorus is not blocked for its title.
- One warning per distinct unknown or overused word, not one per occurrence.

## Tasks

1. Models, interfaces, move-map entries. 2. Parser. 3. Scheme finder. 4. Checker. 5. Gates, review, PR.
