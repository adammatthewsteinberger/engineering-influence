# Albums: an idea to a release package

An album run turns one idea into a concept, a tracklist, the words and the score of every song, engraved sheet music
for each with a songbook that binds them, the band and the singing, a mix and a master of every song, a cover, and a
release package of files and papers. **It uploads nothing.** The package is a folder for you to listen to, review and
send to a distributor yourself. `--no-release` stops the run at the sheet music instead.

## Make one

```
ei book create --kind album "a long drive from the city I grew up in" \
  --genre pop --songs 8 --budget-usd 5 --out ./drive --profile author.toml
```

Add `--no-release` to stop after the sheet music, which needs no voice, band or mastering tools.

- `--genre` names a genre profile. Twelve ship: `blues`, `country`, `electronic_synthpop`, `gospel`, `hymn`,
  `indie_folk`, `jazz_standard`, `pop`, `rnb_soul`, `rock`, `singer_songwriter` and `worship_ccm`. `EI_GENRE_PROFILES`
  names folders of more (`*.toml` files; several folders are separated as in `PATH`), and a profile whose `name` matches a
  shipped one replaces it.
- `--songs` is 1 to 20, default 10. `--album-minutes` sets the whole album's length.
- `--explicit` allows explicit lyrics, but no shipped voice may sing them: see [Voices and licences](#voices-and-licences).
- `--voice` is a voice part (`tenor`), a style a bank has (`warm`) or a bank id (`lem_ds25`). A `bank:mode` such as
  `lem_ds25:civet` limits casting to that bank, but the mode is not chosen: the first mode the catalog lists for the bank
  (`civet` for `lem_ds25`) sings. Anything else stops the cast stage with `VOICEBANK_UNKNOWN`. It only guides the cast stage.
- `--no-release` ends the plan after the sheet music. Without it the run makes the whole album, so the tools below are
  checked first.
- `--profile` is still required, though an album does not use the author's details. The local runtime checks it for every
  kind of book; making it kind-aware is a separate change.

**Only `ei book create` can start an album**, with a release or without one. The REST API, the SDK, MCP, ACP and
`ei run create` refuse every album brief with `RUN_KIND_UNSUPPORTED`, because the brief has no way to ask for no release.

Before anything is saved, these are checked, so a mistake costs seconds and not a tracklist: the genre exists,
LilyPond is installed, and at least one voice may sing an album of this kind (for a release, that needs a person's
attestation first: see [Voices and licences](#voices-and-licences)). A run with a release also checks FluidSynth with its
SoundFont, DiffSinger's checkout and Python, and ffmpeg. Two things are not checked up front: a voicebank's files are
looked for only at the `sing` stage, and the polish programs only at the `polish_vocals` stage, both after the songs are
written. The brief's language must be English, because the lyric rules read the English dictionary.

## What it makes

| Stage | Who does it | What it stores |
|---|---|---|
| `concept` | a model | `concept.md`: the arc, themes and palette |
| `tracklist` | a model | `tracklist.md`: each song's title, premise, form, key, tempo, meter and length |
| `cast` | code | `cast.json`: a voice for every song, and the credit lines the voices' licences require |
| `lyrics` | a model, one song at a time | `lyrics/song_NN.json`, split into syllables |
| `harmony` | a model, one song at a time | `harmony/song_NN.json`: the chords bar by bar |
| `melody` | a model, one sung section at a time | `score/song_NN.json` (what every later stage reads) and `score/song_NN.musicxml` |
| `engrave` | LilyPond | `sheets/song_NN.ly`, `.pdf` and `.svg` (the first page), and `sheets/songbook.pdf` |
| `arrange` | code | `midi/song_NN_vocal.mid` (the melody with its lyrics), `midi/song_NN_band.mid` and one `midi/song_NN_band_<part>.mid` for each part of the band |
| `render_band` | FluidSynth | `stems/song_NN/<part>.wav`, one for each part |
| `sing` | DiffSinger | `ds/song_NN.ds` (the score as the singer reads it), `stems/song_NN/vocal.wav` and `qc/vocal_NN.json` (the voice, and how long the singing ran against the score) |
| `polish_vocals` | your programs | `qc/polish_NN.json` for each song (whether a polished take replaced the guide, and the checks' numbers or the reasons it did not), and `stems/song_NN/vocal_polished.wav` only when it did |
| `mix` | ffmpeg | `mix/song_NN.wav`: the voice and every part of the band, cut to the song's length |
| `master` | ffmpeg | `masters/song_NN.wav` (24-bit, 44.1 kHz), `qc/master_NN.json` for each song and `qc/master_album.json` |
| `artwork` | code | `release/cover.jpg`: a 3000 by 3000 pixel RGB JPEG, a gradient from the title with the title across it |
| `package` | ffmpeg and code | `release/audio/song_NN.flac`, `release/audio/song_NN_16bit.wav`, `release/preview/song_NN.mp3`, `release/metadata.json`, `release/ai_disclosure.json` and `release/manifest.json` |

`--no-release` ends a run at `engrave`. Every stage after it is built, and a run without that flag runs them all.
The stages from `sing` on have only been tested against fakes and real ffmpeg: no run has yet sung a song with a real
voicebank, so listen to the first album before you trust it.

**Where the files land.** `ei book create` writes every file the run stored under `<out>/run/`, with the names in the
table: `<out>/run/sheets/`, `<out>/run/masters/`, `<out>/run/release/` and the rest. The command's last line names
`<out>/run/release` (or `<out>/run/sheets` for a run with `--no-release`). The run itself, its
stems included, is kept in a SQLite file, `state.db`, in the state folder beside `--out` (`<out>.state` unless
`--state-dir` names another). Nothing needs S3.

**The band is written by code, not a model.** Each of the genre's instruments is a part, named for its General MIDI family
(`piano`, `guitar`, `bass`, `synth_pad`): a bass plays the chord's bass note and its fifth, an organ, strings or a pad hold
the chord, a guitar plays it as an arpeggio, and anything else strikes it on every beat. The drums play the genre's groove
(ten ship: `backbeat`, `shuffle`, `four_on_floor`, `gospel_backbeat`, `pocket`, `folk_pulse`, `swing_brushes`, `sparse`,
`half_time` and `none`). The band plays with the genre's swing, a few ticks of drift and a harder chorus than verse. What
drifts comes from a seed made of the run and the song, so the same song is played the same way every time, and the seed is
written into the band file.

**Code checks what a model writes, so a model never judges its own work.** Each song's words, chords and tune are read
back and checked: the syllables against a dictionary, the stress against the beat, the notes against the range of the cast
voice, the length against the plan. Before the words are checked, a word the model wrote whole (`ticking`, as the
prompt asks: in runs 15 to 19 the hyphenated 3% of words held 16 of the 20 unsayable ones, such as `hi-den`) or split into a count the dictionary does not give (`ar-ri-ve`) is split again into the nearest
count one of its pronunciations has, the smaller on a tie, because a word's syllables are its notes. A word whose split the
dictionary allows (`fire` whole or `fi-re`) is left as written. A word the dictionary does not know blocks the song,
because the singer reads each word's sounds from the dictionary and cannot say one it lacks: run 10 got through every
tune and stopped at the singer on `lowtide`, which the model had written `Low-tide` and the hyphen had joined into one
word. A word the dictionary lacks whose hyphens part it into plain words (`Low-tide`, `Sky-turns-brown`) is sung as those
words: every part must be a function word (`we-see`, `sun-is-gone`) or three letters or more, in the dictionary, and
not only an ending (`ing`, `ness`), and the
whole must not be one letter away from a word the dictionary has (`Yellow-ning`, `wind-dow`), because the
dictionary also holds syllables and names (`ning`). A word the singer cannot say that is one letter shorter or longer
than a dictionary word is reported with up to three such words (`the dictionary has 'yellowing'` for `Yellow-ning`,
`the dictionary has 'perchlorate'` for `Per-chor-ate`, which run 17 wrote in all three drafts of a song), so the
redraft knows what it missed. Anything else is left for the check, and the redraft
is told to write each word whole, with a space between words and no hyphens. A song's title is sung in its chorus, so the tracklist check holds every title word to the same dictionary: run 11 titled a song `Stille Nacht`, and no set of lyrics could both sing the title and pass. Some spellings are read from a
word the dictionary has, by the rules of English: an accented letter as the plain one (`Tomás`), a regular ending as the
stem and the ending's sound (`Opie's`, `glints`, `skies`, `boxes`, `glided`, `gliding`, `stopped`), and an invisible
soft hyphen as nothing. The stem must be in the dictionary itself, so a made-up word (`duststired`) stays unknown, and
two letters come off only for `es`: run 16 read `reddus` as `redd` and `s`, which kept `red-dust` whole and blocked it. A song's key
may be written with a sign or a word (`B♭ minor`, `B flat minor`), and a key with no signature of its own (`Db minor`,
which would need eight flats) is read as the key with the same notes that has one (`C# minor`). Chords and notes may use
the signs too (`B♭m`, `F♯4`), and a chord's root may be lowercase. A chord's quality may be any common lead-sheet
spelling (`Bbmin`, `C-7`, `CM7`, `CΔ`, `C°`, `Cø`, `C+`, `Csus`), read as the symbol it means, and a quality written as
its own item in a bar (`["Bb", "m"]`) joins the chord before it. When a model writes a list's objects as one object with
its keys repeated (`[{"label": "verse", "lines": [..], "label": "chorus", "lines": [..]}]`), which JSON would read as only
the last section, the object is split into the sections it runs together, in order. A typographic hyphen (`‐`, `‑`) marks
a syllable break as `-` does. A hyphen left at a syllable's edge (`le- ger`, `to -gether`) still joins the syllables, a whole
number below a thousand is written out as it is said (`Tray 4` is `Tray four`), and a list whose objects were left
unclosed (`[{"label": "verse", "lines": [..], {"label": ..`) is closed where the next object starts, and a stray
quote before a list's next object (`},"{"label"`) is dropped, if that makes the JSON parse: run 18 lost a song's
right chords to the stray quote. If that still does not parse, a list closed twice where an object ends (`["D"]]]}`) is closed once, and
then objects written as escaped strings (`"{\"label\": ..`) are unescaped too, the smallest repair that parses being
used, so a quote a line escapes on purpose is kept: run 19 lost all three of a song's chords to these two. Only the count comes from the dictionary;
where the hyphen falls is a spelling rule and shows only in the sheet music. A song that fails is drafted again with its previous words and their problems quoted, up to three drafts, so a
redraft can keep what passed and change only what failed; if the third fails too the run stops and names the song.
A song's chords are redrafted the same way, with the previous chords quoted: run 18's song 6, told only how many bars
it needed, went from 89 bars to 56 and then 71. A song's tune is written a sung section at a time,
each counted from its own first beat and syllable and then moved into place, because a whole song is hundreds of notes
and a small local model (gpt-oss:20b) judged that too many to write and answered with none. A section repeated with
the same words over the same chords is sung the same and not written again, each section is told how the one before
it ended, and a chorus how high the verses went and that it must stay inside the voice.

The rhythm is set by code, not by the model: each line of words gets an even share of the section's bars, and its
syllables are placed on a grid of eighths (sixteenths when a line is crowded) so that stressed syllables fall on the
strongest beats and no word is heard with its stress on a weaker beat than its unstressed part. A syllable lasts until
the next starts, so no rest falls inside a line, and a line ends on a long note and a breath. The model is shown that
rhythm one syllable a row, with the chord under it, and answers with one pitch for each. This keeps stress right by
construction: a small model asked for the rhythm as well put stressed syllables on weak beats inside words far more
often than the prosody check allows. A section's answer that cannot be read or gives the wrong number of pitches is
asked for again with the reason, up to three times; so is one that the stage's own checks would block (a note the
voice cannot reach), judged on that section alone, so the reason counts bars from the section's start, as its prompt
does. A small model does not keep reliably inside a range it is given, so the range is checked, not trusted. It
also tends to write a man's tune where it would be notated, an octave above where it sounds, so a section that only
fits the voice an octave away is moved there (the tune, rhythm and syllables stay as written); when two octaves fit,
the one nearest where the section before ended is taken. When no octave fits the whole section, a single note past an
edge of the voice is moved by an octave into it, keeping its name. A section that still fails after three tries fails
that draft of the song, not the stage: the song is drafted again with the reason, up to three drafts.

What a failed run kept is written to `--out`. A run that was only interrupted (the process died, the machine slept) continues with `--resume`, and nothing already paid for is bought again. `--resume` runs a failed run's stage again from its start, so fix the cause first: every model call whose prompt is unchanged is replayed from the journal, not paid for again, and a stage with no fix fails the same way at no cost. What the run made is already in `--out`, so continue into a new folder with the old state: `--out NEW_FOLDER --state-dir OLD_FOLDER.state --resume`. Run 18 failed at its chords on song 6 with all twelve songs' lyrics stored; starting over would have redrafted them all.

## Skills

The album's model stages are `concept`, `tracklist`, `lyrics`, `harmony` and `melody`. Each reads the skill guidance the
lock that `EI_SKILL_LOCK` names enables for it ([SKILLS.md](SKILLS.md)), and each song's call is offered the
`read_skill` tool when an enabled skill has reference sections, so a skill imported with `--reference` can be read in
the per-song stages (`lyrics`, `harmony` and `melody`) as well as in `concept` and `tracklist`.

## The tools you install

The sheet music is engraved by [LilyPond](https://lilypond.org), a separate program. Install it (`brew install lilypond`,
`apt install lilypond`), or set `EI_LILYPOND` to its path. It is licensed under the GPL, so `ei` only runs it as a
program and never imports it. Without it the run is refused up front (`ENGRAVER_NOT_FOUND`).

The band is played to sound by [FluidSynth](https://www.fluidsynth.org), also a separate program (LGPL, so also only run,
never imported), with a General MIDI SoundFont, a file of instrument sounds. Install FluidSynth (`brew install fluid-synth`,
`apt install fluidsynth`) or set `EI_FLUIDSYNTH` to its path, and set `EI_SOUNDFONT` to a General MIDI `.sf2` file
(`apt install fluid-soundfont-gm` puts one in `/usr/share/sounds/sf2`; the package bundles none). With `EI_SOUNDFONT`
unset, the first of these that exists is used: `/usr/share/sounds/sf2/FluidR3_GM.sf2`,
`/usr/share/soundfonts/default.sf2`, `/opt/homebrew/share/soundfonts/default.sf2` and
`/usr/local/share/soundfonts/default.sf2`. Without FluidSynth or a SoundFont a run that asks for the release is refused
up front (`RENDERER_NOT_FOUND`).

The mix and master are done by [ffmpeg](https://ffmpeg.org), also a separate program (it may be built with GPL options, so it is only run,
never imported). Install it (`brew install ffmpeg`, `apt install ffmpeg`), install the `audiobook` extra, which bundles one, or
set `EI_FFMPEG` to its path. It must be version 4.4 or newer: the mix turns off `amix`'s normalising, which older builds cannot.
Without it a run that asks for the release is refused up front (`MASTERING_NOT_CONFIGURED`).

**Every bank in the catalog ships as ONNX models for OpenUtau, which DiffSinger's `infer.py` cannot load, so sing them
with `EI_SINGER=onnx`.** That singer runs a renderer the package ships (`onnx_voicebank_render.py.txt`) with a Python
environment of your own that has `onnxruntime`, `numpy` and `pyyaml` installed; it is never imported. Set:

- `EI_SINGER=onnx`;
- `EI_SINGER_PYTHON` to that environment's interpreter (unset, the first `python3` on `PATH` is used);
- `EI_VOICEBANKS` to a folder that holds each bank as its maker ships it, in a folder named by the bank's id
  (`<folder>/lem_ds25/dsconfig.yaml`);
- `EI_VOCODERS` to a folder of the vocoders a bank names but does not bundle, as `<name>.onnx` or `<name>/<name>.onnx`
  (Lem DS 2.5 names the OpenVPI PC-NSF-HiFiGAN 2025.02). A bank that bundles its vocoder in `dsvocoder/` needs none.

A voice's mode is the bank's speaker (`lem_ds25:civet` sings as Civet). Only banks at 44100 Hz with a hop of 512 are
supported. Up front, a run that asks for the release checks that the banks folder, the renderer and a Python are there;
a song's bank is checked when the `sing` stage reaches it, and a phone the bank has no token for is sung as a rest and
listed in the log. On Lem DS 2.5 (Civet) the renderer sang the golden *Amazing Grace* script with 9 of 9 notes within 50
cents and every word heard back by Whisper.

`EI_SINGER=diffsinger`, the default, sings with [DiffSinger](https://github.com/openvpi/DiffSinger) (Apache-2.0) instead,
run from a checkout of its own and a Python environment of its own, and never imported. Set `EI_DIFFSINGER_HOME` to the checkout and
`EI_DIFFSINGER_PYTHON` to the environment's interpreter (unset, the first `python3` on `PATH` is used). A voicebank is
installed by placing its acoustic experiment at `<checkout>/checkpoints/<bank id>` and its variance experiment (the model
that predicts how long each phone lasts and how the pitch moves) at `<checkout>/checkpoints/<bank id>_variance`; that
layout is this package's own. `ei voices show <id>` prints where to get the bank (its maker's page) and its terms
page: download it from its maker yourself. The package never downloads one.

Up front, a run that asks for the release checks only that the checkout holds `scripts/infer.py` and that a Python is
found, and is refused otherwise (`SINGER_NOT_FOUND`). **A voicebank whose files are not in place is found only at the
`sing` stage**, after the songs are written and paid for, and stops the run there with `SINGER_NOT_FOUND`.

**Singing is the first stage that can cost money.** `EI_RENDER_MICRO_USD_PER_SECOND` (0, a local engine, by default) prices
each second still to sing. If the songs left do not fit the run's budget, the run stops before the first song is sung and
waits for your consent to raise the cap, as the video stage does. Continue it with
`ei book create --out DIR --resume --approve-spend`. The estimate `ei book create` prints before a run counts only the
model stages: it does not include singing or polishing.

**The singer's command line is not yet proven.** A song takes two runs of `infer.py`: `variance` (with `--predict dur
--predict pitch`) fills in the script's lengths and pitch, and `acoustic` (with `--spk <mode>`) sings the result. DiffSinger's
documentation confirms only the `infer.py <task> <file> --exp` shape. It also says `ph_num` is the phone count of each
"word", but not whether a word of several syllables is one group or one per syllable; the script writer groups per sung
syllable, as the sample DiffSinger ships does for its one-syllable words. The first real singing run settles all of this,
and a failed run quotes DiffSinger's own message.

The programs above (but not DiffSinger or the polish programs) are also in the `worker-music` image: see [WORKER_IMAGE.md](WORKER_IMAGE.md).

## Polishing the vocals (optional)

**DiffSinger's take is the vocal.** No polish engine ships, and none is recommended: [Spike A](research/album-spike-a-vocal-chain.md)
ran ACE-Step 1.5 cover mode on 10 songs with 3 seeds each, and 0 of 30 tries passed the checks below, so polish was deferred
([ADR 0021](adr/0021-vocals-are-sung-by-diffsinger-and-polished-only-if-qc-passes.md)). The stage runs only a program you
name in `EI_VOCAL_POLISH`.

The guide is always kept. A polished take replaces it only if three checks pass: at least 85% of the score's notes are
within 50 cents (the median pitch of the middle 60% of each note), at most 15% of the lyric's words are heard wrong by a
speech recogniser, and the voice is within a cosine distance of 0.25 of the guide's. That 0.25 is a first guess, not a
measured limit: Spike A's covers drifted 0.11 to 0.29 from their guide. Otherwise the guide is the vocal, and
`qc/polish_NN.json` says why.

**Losing the polish costs realism, not correctness.** A polish program that fails, runs past its time or memory limit,
or cannot be started, and checks that cannot run on a take, keep the guide, say so in `qc/polish_NN.json`, and the run
goes on. **A program that is named and not found stops the run** with `VOCAL_TOOL_NOT_FOUND` at the `polish_vocals` stage:
`EI_VOCAL_POLISH` or `EI_VOCAL_QC` naming a program that is not there, or `EI_VOCAL_POLISH` set without `EI_VOCAL_QC`.
This is not checked before the run starts, so it is found after the songs are sung.

You point the package at two programs of your own, each run in a scratch folder, never imported:

- `EI_VOCAL_POLISH` is run as `<program> --guide guide.wav --out polished.wav --lyrics lyrics.txt --style <text> --seed <number>`
  and must write `polished.wav`. `lyrics.txt` holds the song's words in lower case, one space apart, without punctuation.
- `EI_VOCAL_QC` is run as `<program> in.wav` and must print one JSON object:
  `{"step": <seconds between pitch frames>, "hertz": [<pitch of each frame, 0 for none>], "text": "<the words heard>", "voice": [<speaker embedding>]}`.
  It is run on the guide and on the polished take.

Both programs, like every tool an album runs (LilyPond, FluidSynth, DiffSinger, ffmpeg), get only an allow-listed
environment: `PATH`, `HOME`, `LANG`, `TZ`, `TMPDIR`, `TEMP`, `TMP`, `SYSTEMROOT` and `JAVA_HOME`, and any variable whose
name starts with `LC_`, `TEXMF`, `TEXINPUTS`, `OSFONTDIR`, `TEX4HT`, `LUAINPUTS` or `TTFONTS` (the list is shared with the
TeX tools, and `shell_escape` is set to `f`). A variable such as `HF_HOME`, `CUDA_VISIBLE_DEVICES` or `VIRTUAL_ENV` is
dropped; make the program set what it needs itself.

With `EI_VOCAL_POLISH` unset, every song keeps its guide and nothing is spent. Polishing is priced like singing, by
`EI_RENDER_MICRO_USD_PER_SECOND`, and waits for your consent before the first song if the budget does not cover it. The
contract is this package's own.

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
44.1 kHz stereo WAV. `EI_MASTER_LUFS` (-30 to -5) and `EI_MASTER_TRUE_PEAK` (-6 to 0) change the two numbers; a value
outside its range, or not a number, stops with `MASTERING_NOT_CONFIGURED`. -14 LUFS is Spotify's playback reference, a
convention and not a rule, so missing it only warns.

| The gate | Stops the run | Only warns |
|---|---|---|
| Loudness | | integrated more than 1 LU from the target; loudest short-term reading above -8 LUFS (over-compressed) |
| Peak | a true peak above the ceiling; a sample at full scale (clipping) | |
| Samples | NaN or infinite samples; a mix that is silent all through; more than six seconds of silence in a row | |
| Album | | masters more than 1.5 LU apart (`qc/master_album.json`) |

A blocking issue stops the run and names the song and every problem; the masters already made are kept, and nothing of
the song that failed is stored. Warnings are written to the song's `qc/master_NN.json`. The levels and gate are
this package's own first choices, to be set by listening.

## The release package

The `package` stage makes what a distributor asks for, from the masters, and lists it. All of it is in `release/`:

- **Audio.** Each master as a FLAC (24-bit, tagged with the title, album, track number, genre and a comment that says the
  lyrics, music and vocals are AI-generated), as a 16-bit WAV (dithered, the form some distributors want) and as a
  30-second MP3 preview that starts 30 seconds in, fades in and out, and is 192 kbps.
- **The cover.** `release/cover.jpg`, 3000 by 3000 pixels, painted from the title with Pillow (the `publishing` extra). The
  same run gives the same cover. It is a plain gradient with the title: a distributor will accept it, and you may well
  want to replace it with your own art.
- **`metadata.json`.** The album and each track: title, genre, explicit flag, length, voice. **The UPC, the ISRC of every
  track and the ISWC are `null`**: a distributor or a registry gives you those, and the package does not make them up.
  The artist, the label and the release date are `null` too, for you to fill in.
- **`ai_disclosure.json`.** The lyrics, music and vocals are recorded as AI-generated, and the artwork (a gradient cover
  drawn by code, not by a model) and the mixing and mastering as automated, with the voice credits the voicebank licences require, and `human_listen_through` is `false`:
  no person has heard it. Distributors ask for this (Spotify and DistroKid ask for AI disclosure; their policies are
  moving), so say it when you upload. If you replace the cover with your own art, change `artwork` to match.
- **`manifest.json`.** Written last, so an album with a manifest is complete. It records the package version, the versions of
  ffmpeg, LilyPond and FluidSynth (`unknown` for one it could not ask), the SHA-256 of every master, every file in
  `release/` and every record in `qc/`, and the records themselves. `uploaded` is `false` and stays so.

A run that was killed part way continues with `--resume`, and only what is missing is encoded again. A run that *failed* (ffmpeg could not encode a file, say) runs the stage again with `--resume` once the cause is fixed, as for every stage.

**What to know before you release it.**

- **Nothing is uploaded.** Publishing is yours to do, and the package never contacts a distributor.
- **Listen first.** The levels, the gate and the checks are first choices, and the mix is a fixed balance.
- **The copyright position is weak.** In the United States, work made fully by a machine with no human authorship is not
  protected; the Copyright Office's report says so, and the Supreme Court declined to hear the case that tested it on
  2 March 2026. A fully automatic album is such a work unless a person shapes it. This is not legal advice: ask someone who
  gives it.
- **Read each voicebank's terms.** The catalog records what each licence allows, and the cast stage only picks a voice
  that allows the use, but it is the licence you accepted that binds you.
- **Not every outlet takes it.** Bandcamp prohibits music made wholly or substantially with AI.

## Training a voice of your own

`ei voices train my_voice --corpus lem_singing --part tenor --by "Your Name"` prints the steps to train a DiffSinger voice
from a singing corpus, and a catalog entry to keep it under. **It trains, downloads and changes nothing**: the steps are
for you to run, on a machine with a GPU, and the package has never run them.

- `--corpus` is `lem_singing` (the Lem Singing Corpus: English and Japanese, about 10 hours, released as CC BY 4.0 with
  credit to wik_wav, as its maker's page says) or `own` (your own recordings, or a singer's with their written
  consent that covers a released album and a synthetic copy of the voice).
- The commands are DiffSinger's own, from its `docs/GettingStarted.md`: `scripts/binarize.py`, then `scripts/train.py
  --exp_name my_voice`, then the same `train.py` with a variance config as `my_voice_variance`. Both land in
  `checkpoints/` of the checkout `EI_DIFFSINGER_HOME` names, which is where `ei` looks. **DiffSinger's documentation does not
  name the variance config and does not say where an export lands**, and the recipe says so. `ei` has the variance model
  predict durations and pitch, which needs `ph_num`, `note_seq` and `note_dur` in the data; the Lem corpus, as its page
  describes it, has phones and durations only.
- The catalog entry fails closed. It needs three attestations before it may sing a release: `license` (the maker has
  said a released album may use the voice, or you hold the rights to your own), `terms_review` and `vocoder` (its output terms are
  `unstated`). `ei voices list` says what is missing. Put the entry in a folder `EI_VOICE_CATALOGS` names, set the real range,
  and record each checkpoint's sha256. **The registry keeps those hashes but the singer does not check them yet**, and a
  checkpoint is a pickle, which runs code when loaded: use only ones you trained. `ei` cannot sing the voice for you to
  hear before it is attested, so listen with DiffSinger's own `scripts/infer.py`.
- **Not settled.** Lem's page does not say whether a model trained from the corpus counts as "the Lem voicebank", whose terms
  ask for credit to Lem and ban NFT and crypto use. Its synthetic extension is CC BY-NC-SA 4.0 and is not for a release.
  Project AI❤dol's English corpus, which an earlier note listed, was looked for and not found on a primary page, so it is not
  offered. Ask the maker, and read the dataset card, before you release a voice trained from a corpus.

## Voices and licences

The package carries a catalog of what each voicebank's licence allows. It never downloads or bundles a voicebank. The cast
stage picks only voices whose terms allow the use, and fails closed with `VOICEBANK_LICENSE_UNVERIFIED` (something a person
can attest is missing) or `NO_ELIGIBLE_VOICE` (the terms rule it out) when none does. `ei voices list` shows them. Four
banks ship, all `free` for commercial use, with ten voices between them (a voice is `bank:mode`):

| Bank | Part | Voices (modes) | Vocoder output | Religious | Political | Explicit |
|---|---|---|---|---|---|---|
| `lem_ds25` | baritone | `civet`, `phascogale`, `quoll` | `yes` | `allowed` | `allowed` | `unstated` |
| `hoshino_hanami_v1` | mezzo | `root`, `fragrance`, `nectar` | `unstated` | `no_proselytizing` | `banned` | `unstated` |
| `leona_ds_beta` | mezzo | `core`, `catnip`, `catnap` | `unstated` | `no_proselytizing` | `banned` | `unstated` |
| `chiaki_v1_7` | mezzo | `default` | `unstated` | `unstated` | `unstated` | `unstated` |

**None of the four may sing a release until a person records an attestation.** The catalog holds no hash of any terms
page (`terms_sha256` is empty), so every bank needs a `terms_review` attestation: you read the live terms page and say so.
A bank whose vocoder output is `unstated` (all but `lem_ds25`) also needs a `vocoder` attestation. A `paid_license` or
`permission` bank (none ships; a voice you train is one) also needs a `license` attestation. An attestation dated before
the catalog's `terms_retrieved`, or a `terms_review` made against another hash, does not count, so a changed catalog entry
needs a new review. Spike A found that the Lotte V banks also sing with the OpenVPI vocoder, whose output may be used
commercially, but the catalog still records their bundled vocoder, so the `vocoder` attestation is still needed.

Attestations are kept in the file `EI_VOICES_ATTESTATIONS` names. Without it `ei voices attest` refuses
(`VOICEBANK_INVALID`) and a run sees no attestation. `--by` is required and kept with the record.

```
export EI_VOICES_ATTESTATIONS=~/ei-attestations.toml
ei voices list
ei voices show lem_ds25
ei voices attest lem_ds25 terms_review --by "Your Name"
ei voices attest chiaki_v1_7 terms_review --by "Your Name"
ei voices attest chiaki_v1_7 vocoder --by "Your Name"
```

`ei voices` has four commands: `list`, `show`, `attest` and `train`. It exits 0, or 2 when a bank or corpus is unknown or
an attestation cannot be kept. An attestation records only that a person checked; read the terms yourself first.

**A run with `--no-release` needs no attestation**: the licence checks apply only to a release. The content checks apply
to every run, and a flag the run needs must be `allowed` (`unstated` counts as no):

- **Religious.** The genres `gospel`, `hymn` and `worship_ccm`, or a concept the model marks religious, can be sung only by
  a bank whose religious terms are `allowed`. Of the shipped banks that is `lem_ds25` alone.
- **Political.** A concept the model marks political can be sung only by `lem_ds25` among the shipped banks. This is
  checked at the cast stage, after the concept is written.
- **Explicit.** No shipped bank allows explicit songs, and the check runs before the run is saved, with `--no-release`
  too. An album with `--explicit` needs a bank of your own, in a folder `EI_VOICE_CATALOGS` names, with
  `explicit = "allowed"` (and, for a release, its attestations).

## What the output is

The sheet music is a lead sheet: chord names above one melody line, with the words under it. A melody that sits below
middle C, as a man's voice does, is written in the treble clef with a small 8 under it, which means it sounds an octave
lower than written; that keeps a baritone line on the staff instead of on ledger lines below it. The MusicXML file marks
the same clef, so a notation program shows it the same way. The PDF is engraved fresh
each run and is not byte for byte the same twice; the stored copy is the first one made. The songs are written by a model,
so treat the result as a draft for a person to review, not as a finished work.

## Decisions and research

The decisions behind the album kind, each with a dated note where what shipped differs:

- [ADR 0019](adr/0019-an-album-is-a-work-kind-written-score-first.md): an album is a work kind, written score-first.
- [ADR 0020](adr/0020-gpl-tools-run-as-subprocesses-and-cmudict-data-is-vendored.md): GPL tools run as separate programs, and the CMUdict data is vendored.
- [ADR 0021](adr/0021-vocals-are-sung-by-diffsinger-and-polished-only-if-qc-passes.md): vocals are sung by DiffSinger and polished only if the checks pass.
- [ADR 0022](adr/0022-voices-come-from-a-license-checked-registry-and-casting-fails-closed.md): voices come from a licence-checked registry, and casting fails closed.

The research they rest on:

- [Lyric prosody, stress and rhyme](research/album-prosody-and-rhyme.md)
- [Spike 0: can a language model write checkable melodies?](research/album-spike-0-llm-melody.md)
- [Spike A: the vocal chain](research/album-spike-a-vocal-chain.md)
- [Spike B: which engraver draws the lead sheet?](research/album-spike-b-engraving.md)
- [Singing voicebank licences](research/singing-voicebank-licences.md)
- [Vocal ranges, tessitura and singability](research/vocal-ranges.md)
- [Mastering and release hygiene for streaming](research/mastering-for-streaming.md)
- [Licences of the audio and notation tools](research/gpl-tool-licences.md)
