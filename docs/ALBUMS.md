# Albums: an idea to sheet music

An album run turns one idea into a concept, a tracklist, the words and the score of every song, and engraved sheet music
for each, with a songbook that binds them. **This build stops there.** The recording, mixing, mastering and release stages
are designed but not built, so a run needs `--no-release`, and nothing sings yet.

## Make one

```
ei book create --kind album "a long drive from the city I grew up in" \
  --genre pop --songs 8 --budget-usd 5 --out ./drive --profile author.toml --no-release
```

- `--genre` names a genre profile (`pop`, `indie_folk`, `gospel` and the rest; `EI_GENRE_PROFILES` adds more).
- `--songs` is 1 to 20, default 10. `--album-minutes` sets the whole album's length. `--explicit` allows explicit lyrics.
- `--voice` is a voice part, a style or a voice id (`lem_ds25:civet`). It only guides the cast stage today.
- `--no-release` is required for now. Without it the run is refused before anything is saved or spent. Only `ei book create` can pass it: the REST API, MCP, ACP and `ei run create` have no such option yet, so they cannot start an album in this build.
- `--profile` is still required, though an album does not use the author's details. The local runtime checks it for every
  kind of book; making it kind-aware is a separate change.

Before anything is saved, three things are checked, so a mistake costs seconds and not a tracklist: the genre exists,
LilyPond is installed, and at least one voice may sing an album of this kind. The brief's language must be English,
because the lyric rules read the English dictionary.

## What it makes

| Stage | Who does it | What it stores |
|---|---|---|
| `concept` | a model | `concept.md`: the arc, themes and palette |
| `tracklist` | a model | `tracklist.md`: each song's title, premise, form, key, tempo, meter and length |
| `cast` | code | `cast.json`: a voice for every song, and the credit lines the voices' licences require |
| `lyrics` | a model, one song at a time | `lyrics/song_NN.json`, split into syllables |
| `harmony` | a model, one song at a time | `harmony/song_NN.json`: the chords bar by bar |
| `melody` | a model, one song at a time | `score/song_NN.json` (what every later stage reads) and `score/song_NN.musicxml` |
| `engrave` | LilyPond | `sheets/song_NN.ly`, `.pdf` and `.svg` (the first page), and `sheets/songbook.pdf` |

The recording and release stages (`arrange`, `render_band`, `sing`, `polish_vocals`, `mix`, `master`, `artwork` and
`package`) are in the plan but have no code yet.

**Code checks what a model writes, so a model never judges its own work.** Each song's words, chords and tune are read
back and checked: the syllables against a dictionary, the stress against the beat, the notes against the range of the cast
voice, the length against the plan. A song that fails is drafted once more with the problems quoted; if it fails again the
run stops and names the song. A failed run is final, and what it kept is written to `--out`. A run that was only interrupted (the process died, the machine slept) continues with `--resume`, and nothing already paid for is bought again.

## The one tool you install

The sheet music is engraved by [LilyPond](https://lilypond.org), a separate program. Install it (`brew install lilypond`,
`apt install lilypond`), or set `EI_LILYPOND` to its path. It is licensed under the GPL, so `ei` only runs it as a
program and never imports it. Without it the run is refused up front (`ENGRAVER_NOT_FOUND`).

## Voices and licences

The package carries a catalog of what each voicebank's licence allows. It never downloads or bundles a voicebank. The cast
stage picks only voices whose terms allow the use, and fails closed with `VOICEBANK_LICENSE_UNVERIFIED` or
`NO_ELIGIBLE_VOICE` when none does. `ei voices list` shows them.

## What the output is

The sheet music is a lead sheet: chord names above one melody line, with the words under it. The PDF is engraved fresh
each run and is not byte for byte the same twice; the stored copy is the first one made. The songs are written by a model,
so treat the result as a draft for a person to review, not as a finished work.
