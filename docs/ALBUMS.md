# Albums: an idea to sheet music

An album run turns one idea into a concept, a tracklist, the words and the score of every song, and engraved sheet music
for each, with a songbook that binds them. **A run stops there.** The band's MIDI and its sound, and the singing, are built (see below), but
no run reaches them yet: the release stages are designed but not all built, so a run needs
`--no-release`, which stops it at the sheet music.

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
| `arrange` | code | `midi/song_NN_vocal.mid` (the melody with its lyrics), `midi/song_NN_band.mid` and one `midi/song_NN_band_<part>.mid` for each part of the band |
| `render_band` | FluidSynth | `stems/song_NN/<part>.wav`, one for each part |
| `sing` | DiffSinger | `ds/song_NN.ds` (the score as the singer reads it), `stems/song_NN/vocal.wav` and `qc/vocal_NN.json` (the voice, and how long the singing ran against the score) |
| `polish_vocals` | your programs | `qc/polish_NN.json` for each song (whether a polished take replaced the guide, and the checks' numbers or the reasons it did not), and `stems/song_NN/vocal_polished.wav` only when it did |
| `mix` | ffmpeg | `mix/song_NN.wav`: the voice and every part of the band, cut to the song's length |
| `master` | ffmpeg | `masters/song_NN.wav` (24-bit, 44.1 kHz), `qc/master_NN.json` for each song and `qc/master_album.json` |

The release stages (`artwork` and `package`) are in the plan but have no code yet. `arrange`, `render_band`, `sing`,
`polish_vocals`, `mix` and `master` are built and tested, but no run reaches them: `--no-release` ends a run at
`engrave`, and a run with a release is refused until the stages after them exist.

**The band is written by code, not a model.** Each of the genre's instruments is a part, named for its General MIDI family
(`piano`, `guitar`, `bass`, `synth_pad`): a bass plays the chord's bass note and its fifth, an organ, strings or a pad hold
the chord, a guitar plays it as an arpeggio, and anything else strikes it on every beat. The drums play the genre's groove
(ten ship: `backbeat`, `shuffle`, `four_on_floor`, `gospel_backbeat`, `pocket`, `folk_pulse`, `swing_brushes`, `sparse`,
`half_time` and `none`). The band plays with the genre's swing, a few ticks of drift and a harder chorus than verse. What
drifts comes from a seed made of the run and the song, so the same song is played the same way every time, and the seed is
written into the band file.

**Code checks what a model writes, so a model never judges its own work.** Each song's words, chords and tune are read
back and checked: the syllables against a dictionary, the stress against the beat, the notes against the range of the cast
voice, the length against the plan. A song that fails is drafted once more with the problems quoted; if it fails again the
run stops and names the song. A failed run is final, and what it kept is written to `--out`. A run that was only interrupted (the process died, the machine slept) continues with `--resume`, and nothing already paid for is bought again.

## The tools you install

The sheet music is engraved by [LilyPond](https://lilypond.org), a separate program. Install it (`brew install lilypond`,
`apt install lilypond`), or set `EI_LILYPOND` to its path. It is licensed under the GPL, so `ei` only runs it as a
program and never imports it. Without it the run is refused up front (`ENGRAVER_NOT_FOUND`).

The band is played to sound by [FluidSynth](https://www.fluidsynth.org), also a separate program (LGPL, so also only run,
never imported), with a General MIDI SoundFont, a file of instrument sounds. Install FluidSynth (`brew install fluid-synth`,
`apt install fluidsynth`) or set `EI_FLUIDSYNTH` to its path, and set `EI_SOUNDFONT` to a General MIDI `.sf2` file
(`apt install fluid-soundfont-gm` puts one in `/usr/share/sounds/sf2`; the package bundles none). Without them a run that
asks for the release is refused up front (`RENDERER_NOT_FOUND`).

The mix and master are done by [ffmpeg](https://ffmpeg.org), also a separate program (it may be built with GPL options, so it is only run,
never imported). Install it (`brew install ffmpeg`, `apt install ffmpeg`), install the `audiobook` extra, which bundles one, or
set `EI_FFMPEG` to its path. It must be version 4.4 or newer: the mix turns off `amix`'s normalising, which older builds cannot.
Without it a run that asks for the release is refused up front (`MASTERING_NOT_CONFIGURED`).

The vocals are sung by [DiffSinger](https://github.com/openvpi/DiffSinger) (Apache-2.0), run from a checkout of its own
and a Python environment of its own, and never imported. Set `EI_DIFFSINGER_HOME` to the checkout and
`EI_DIFFSINGER_PYTHON` to the environment's interpreter. A voicebank is installed by placing its acoustic experiment at
`<checkout>/checkpoints/<bank id>` and its variance experiment (the model that predicts how long each phone lasts and how
the pitch moves) at `<checkout>/checkpoints/<bank id>_variance`; that layout is this package's own. `ei voices show <id>`
says where to get a bank, and the package never downloads one.
Without them a run that asks for the release is refused up front (`SINGER_NOT_FOUND`).

**Singing is the first stage that can cost money.** `EI_RENDER_MICRO_USD_PER_SECOND` (0, a local engine, by default) prices
each second still to sing. If the songs left do not fit the run's budget, the run stops before the first song is sung and
waits for your consent to raise the cap, as the video stage does.

**The singer's command line is not yet proven.** A song takes two runs of `infer.py`: `variance` (with `--predict dur
--predict pitch`) fills in the script's lengths and pitch, and `acoustic` (with `--spk <mode>`) sings the result. DiffSinger's
documentation confirms only the `infer.py <task> <file> --exp` shape. It also says `ph_num` is the phone count of each
"word", but not whether a word of several syllables is one group or one per syllable; the script writer groups per sung
syllable, as the sample DiffSinger ships does for its one-syllable words. The first real singing run settles all of this,
and a failed run quotes DiffSinger's own message.

## Polishing the vocals (optional)

DiffSinger's take is the guide, and it is always kept. A song-generation engine such as ACE-Step may re-render it for realism,
and its take replaces the guide only if three checks pass: at least 85% of the score's notes are within 50 cents (the median
pitch of the middle 60% of each note), at most 15% of the lyric's words are heard wrong by a speech recogniser, and the voice
is within a cosine distance of 0.25 of the guide's (a first guess, to be set by measurement). Otherwise the guide is the
vocal, and `qc/polish_NN.json` says why. **Losing the polish costs realism, not correctness**, so an engine that fails, or checks that cannot run, never stop a run.

Neither engine ships. You point the package at two programs of your own, each run in a scratch folder, never imported:

- `EI_VOCAL_POLISH` is run as `<program> --guide guide.wav --out polished.wav --lyrics lyrics.txt --style <text> --seed <number>`
  and must write `polished.wav`. `lyrics.txt` holds the song's words in lower case, one space apart, without punctuation.
- `EI_VOCAL_QC` is run as `<program> in.wav` and must print one JSON object:
  `{"step": <seconds between pitch frames>, "hertz": [<pitch of each frame, 0 for none>], "text": "<the words heard>", "voice": [<speaker embedding>]}`.
  It is run on the guide and on the polished take.

Both programs get only an allow-listed environment (`PATH`, `HOME`, `LANG`, `TZ`, `TMP*` and `LC_*`), so a variable such as `HF_HOME`, `CUDA_VISIBLE_DEVICES` or `VIRTUAL_ENV` is dropped; make the program set what it needs itself. A program that runs past its time or memory limit, or cannot be started, is a failed polish, and the guide is kept.

With `EI_VOCAL_POLISH` unset, every song keeps its guide and nothing is spent. Polishing is priced like singing, by
`EI_RENDER_MICRO_USD_PER_SECOND`, and waits for your consent before the first song if the budget does not cover it. The
contract is this package's own: the spike that measures ACE-Step against the three limits writes the first programs.

## Mixing and mastering

The `mix` stage sums the voice and the band's parts at fixed levels: the voice as it is, the drums and bass 6 dB down, every
other instrument 9 dB down. These are a starting balance, not a measured one. **The voice is the polished take only when
`qc/polish_NN.json` says it passed**; a polished file that failed its checks can still be in the store, and the guide is
the vocal then. **Every stem is cut to the score's length**: FluidSynth plays on until every voice has died away (a 10.7 s
song gave a 17.9 s stem), so the sound after the last bar is dropped, and the mix ends with a quarter-second fade. The mix
is kept as 32-bit floating point because the sum of stems may pass full scale and must not be clipped before the level is set.

The `master` stage measures the mix (ITU-R BS.1770 integrated loudness, by ffmpeg's `ebur128`), raises it by the gain that
reaches **-14 LUFS**, and runs a limiter set 1.5 dB under a **-1 dBTP** true-peak ceiling, at four times the sample rate so that a
peak between two samples is seen. If the limiter took loudness back and left the master more than 0.3 LU off, the missing
gain is added once more. It does not compress: it is a gain and a limiter that touches only peaks. The result is a 24-bit
44.1 kHz stereo WAV. `EI_MASTER_LUFS` and `EI_MASTER_TRUE_PEAK` change the two numbers; -14 LUFS is Spotify's playback
reference, a convention and not a rule, so missing it only warns.

| The gate | Stops the run | Only warns |
|---|---|---|
| Loudness | | integrated more than 1 LU from the target; loudest short-term reading above -8 LUFS (over-compressed) |
| Peak | a true peak above the ceiling; a sample at full scale (clipping) | |
| Samples | NaN or infinite samples; a mix that is silent all through; more than six seconds of silence in a row | |
| Album | | masters more than 1.5 LU apart (`qc/master_album.json`) |

A blocking issue stops the run and names the song and every problem; the masters already made are kept, and nothing of
the song that failed is stored. Warnings are written to the song's `qc/master_NN.json`. The levels and gate are
this package's own first choices, to be set by listening.

## Voices and licences

The package carries a catalog of what each voicebank's licence allows. It never downloads or bundles a voicebank. The cast
stage picks only voices whose terms allow the use, and fails closed with `VOICEBANK_LICENSE_UNVERIFIED` or
`NO_ELIGIBLE_VOICE` when none does. `ei voices list` shows them.

## What the output is

The sheet music is a lead sheet: chord names above one melody line, with the words under it. The PDF is engraved fresh
each run and is not byte for byte the same twice; the stored copy is the first one made. The songs are written by a model,
so treat the result as a draft for a person to review, not as a finished work.
