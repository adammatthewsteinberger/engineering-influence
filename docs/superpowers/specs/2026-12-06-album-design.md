# Plan: Album kind — idea → lyrics → score → sheet music → sung, mastered album

Status: historical design, 2026-12-06. What shipped differs; [docs/ALBUMS.md](../../ALBUMS.md) and ADRs 0019 to 0022 are current. Not built: `ei voices install` and `ei voices add` (the commands are `list`, `show`, `attest` and `train`), `ei doctor --music`, `examples/album/`, `runtime/music_tool_selector.py`, the `music` extra, a Verovio preview (LilyPond draws the SVG), `scripts/music/`, `EI_SINGER`, `EI_VOICES_DIR`, `EI_ACESTEP_HOME`, `EI_ACESTEP_PYTHON`, `EI_VOCAL_QC_PYTHON`, `EI_RENDER_MAX_SECONDS`, `lyric_tells.toml`, the paid catalog entries, the S3 or file store requirement (an album is kept in the local SQLite state file), a git commit in the manifest, and starting an album from the REST API, MCP, ACP or `ei run create` (only `ei book create` can). ACE-Step polish was deferred by Spike A.

## Context

The user wants `ei` to take a single album idea and produce a complete, Spotify-release-ready album:
lyrics for every song, a melody/chord score per song, engraved sheet music, sung vocals plus band
accompaniment, mixed and mastered audio, and a release package. Decisions already made with the user:

- **Score-first.** lyrics → melody/chords (the score) → sheet music → rendered audio. The score is the
  single source of truth; every downstream artifact is derived from it, so the sheet music always
  matches what you hear. Research confirmed this is also the most reliable path: no open model emits
  syllable-aligned, singable lead sheets, but an LLM writing a structured JSON score validated by
  deterministic checkers is correct by construction.
- **Bar: tracks you'd release on Spotify.** Vocal realism, streaming-spec mastering, and honest AI
  disclosure are in scope; auto-uploading to distributors is not (AGENTS.md forbids agent publishing).
- **Vocals: hybrid, auto-checked.** DiffSinger sings the exact score; ACE-Step 1.5 re-renders for
  polish; pitch-tracking + Whisper lyric checks + a voice-fingerprint check must pass or the run keeps
  the DiffSinger take.
- **Fully automatic.** No human review pauses. The release package therefore discloses lyrics, music,
  and vocals as AI-generated (DDEX AI credits), and docs state plainly that fully automatic output has a
  weak copyright position (USCO Part 2; *Thaler* cert denied 2026-03-02).
- **Voice bank of ~a dozen voices the system casts from; users can add more.** Each voice carries
  license facts; release mode only casts voices whose license allows commercial use.
- **Any genre from day one** — genres are data profiles, not code.

## Architecture fit (from the codebase scan)

- Add `BookKind.ALBUM` (`src/engineering_influence/models/book_kind.py`). A new enum value is an
  additive minor change; renaming to `WorkKind` would break SDK + snapshots — ADR records the misnomer
  and defers a rename to contract v2. Follow the screenplay path: checkers first (#172/#173 pattern),
  then the kind (#174, ~35 files), then one stage executor per PR.
- Reuse, don't reinvent:
  - `StageRecipesInterface` / `StagePlan` / `StageRecipe` → new `services/album_recipes.py`.
  - `ModelStageExecutor` + `StageOutputCheckInterface` (one repair call) for `concept`/`tracklist`.
  - Per-song loop/skip/redraft pattern from `ScreenplayDraftStageExecutor`.
  - Story-bible pattern (`services/story_bible_parser.py` → bounded frozen model → pure checks in
    `services/continuity_checker.py`) for every music parser/checker.
  - `ProcessRunnerInterface` + `ToolLimits` (`infrastructure/process/process_runner.py`) for every
    external tool; status-object-not-raise style of `infrastructure/typesetting/latex_screenplay_typesetter.py`.
  - Spend-consent pricing of `services/video_stage_executor.py` for render stages.
  - Selector pattern of `runtime/narrator_selector.py`; subprocess-in-own-venv pattern of
    `infrastructure/narration/kokoro_mlx_narrator.py`; ffmpeg discovery from
    `infrastructure/narration/ffmpeg_audio_encoder.py` (factor into `infrastructure/process/ffmpeg_executable.py`).
  - `CallModel` journaling → re-runs replay lyrics/composition calls at zero cost.
  - `models/quality_issue.py` for findings (blocking vs warning).
- Storage: album runs require the S3 (`infrastructure/object_storage/s3_artifact_store.py`) or file
  artifact store — stems are too big for `SqlModelArtifactStore` rows; refuse to start otherwise.

## License boundary (repo is MIT)

GPL-3 tools run **only as subprocesses**, never imported: LilyPond, MuseScore, FluidSynth (LGPL CLI). Other tools (ffmpeg, whose licence depends on the build; Apache-2.0 DiffSinger; ACE-Step; QC tools) also run as subprocesses, in their own venvs. Banned imports enforced by a new architecture
rule `gpl_library_imports_anywhere` in `tests/architecture/architecture_metrics.py` + `test_rules.py`:
`cmudict` (the PyPI package is GPL-3!), `pronouncing`, `pedalboard`, `matchering`, `dawdreamer`,
`phonemizer`, `abjad`, `ly`, `mingus`, `espeakng`. CMUdict **data** (cmusphinx, unrestricted) is
vendored under `assets/` with its notice; rhyme/syllable logic is reimplemented (and fixes
`pronouncing`'s secondary-stress rhyme bug). Allowed imports: `verovio` (LGPL wheel), `numpy`;
`music21` and `pyloudnorm` in `test` extra only. Skip `g2p_en` (calls `nltk.download` at import).

## Craft guidance comes from the vibey skills (existing skill lock, no new plumbing)

Prose mechanics, narrative structure, and music theory reach the model through the repo's existing
hash-locked skill mechanism (`docs/SKILLS.md`, ADR 0008 slice 5): `ei skills import SKILL.md
(--stage S | --reference)` → `ei skills add` → `ei skills enable NAME STAGE`, read at run time when
`EI_SKILL_LOCK` is set (`runtime/stage_executor_runtime.py:_guidance` → `LockStageGuidance` +
read-only `ReadSkillTool`). Skill stage names are free strings (`models/skill_lock_entry.py`), so album
stages work as-is. Requirements for the album work:

- **Every album model stage accepts `StageGuidanceInterface`** and the `read_skill` tool — the per-song
  `lyrics`/`harmony`/`melody` executors take guidance exactly like the existing drafting executors, so a
  locked skill's text and reference index land at the end of each song's prompt.
- **Recommended skill → stage map** (documented in `docs/ALBUMS.md`, scripted in
  `examples/album/skills.sh`, which imports from the user's installed vibey plugin cache — the skill text
  is never vendored into this public repo):

  | vibey skill | Mode | Album stages |
  |---|---|---|
  | `writing-craft:prose-mechanics` (27 KB, over the 8,000-char part cap) | stage text: sections *Sentence mechanics: the stress position*, *Word-level mechanics: Anglo-Saxon / Latinate*, *How AI prose fails*, *Overriding AI prose defaults*; plus `--reference` for the rest | `lyrics` (and its repair) |
  | `writing-craft:narrative-structure`, `entertainment-comedy-drama-storytelling:story-reference` | `--reference` | `concept`, `tracklist`, `lyrics` |
  | `music-theory-fundamentals:music-pitch-scales-rhythm-timbre-and-chords`, `music-functional-harmony-counterpoint-and-form`, `music-analysis-jazz-popular-non-western-and-meaning` | `--reference` | `tracklist`, `harmony`, `melody` |
  | `music-theory-fundamentals:music-claims-harmonic-series-psychoacoustics-and-tuning` | `--reference` | `harmony` |

- **Deterministic checks cite the same skills.** The lyrics check's AI-tell word list, uniform-line-length
  and participial-clause heuristics, and the "emphasis lands at the end" rule (stress position → title /
  key word on the phrase-final strong beat) are derived from *prose-mechanics § How AI prose fails* and
  *§ Stress position*; the list ships as a data file (`infrastructure/music_profiles/lyric_tells.toml`)
  with the skill cited, so checks stay deterministic and offline.
- The skill lock stays optional: with no lock the stages still run (prompt templates carry a short
  built-in craft summary), but `ei doctor --music` warns when album stages have no craft skills enabled.

## Brief, genre profiles, voice bank

**Brief:** `album: AlbumBriefV1 | None` nested in `contracts/brief/v1/book_brief_v1.py`
(pure model `models/music/album_spec.py`): `songs` (1–20, default 10), `genre` (profile name),
`voice` (optional preference: part/style or a specific voice id), `minutes`, `explicit`. Invariant:
`album` set iff `kind is ALBUM`; refuse `target_words/trim_size/violence/heat`. Release is a
`CreateRun.create(release=...)` arg; CLI flags `--songs --genre --voice --album-minutes --explicit --no-release`.

**Genre profiles (data, user-extensible):** TOML files in
`infrastructure/music_profiles/genres/*.toml`, extra dirs via `EI_GENRE_PROFILES`, loaded through a
`GenreProfileLibraryInterface`. Ship ~12 at launch (pop, rock, indie/folk, country, R&B/soul,
singer-songwriter, worship/CCM, hymn/congregational, gospel, jazz standard, blues, electronic/synth-pop).
Each profile sets: allowed forms, length band, tempo/meter options, harmony style (functional vs
loop/modal, allowed mixture chords), step-inertia & leap weights (folk/hymn ~0.51 vs pop ~0.02 per
Hamilton & Pearce data), swing/microtiming, instrumentation (GM programs/SoundFont presets), drum
groove patterns, preferred voice styles, singalong range flag. Style rules are profile-weighted
**warnings**; physics rules (range, true peak, clipping) are hard everywhere.

**Voice bank:** a registry, metadata only. The package never downloads or bundles voicebanks: most
passing banks forbid re-upload/mirroring (Lem's newer terms allow whole, unmodified redistribution; we still do not bundle), and Lem's download counts as accepting its terms.

License research (26 English-capable DiffSinger banks checked, primary sources, 2026-12-06) found only
**4 free-for-commercial banks**, so "a dozen voices" is reached by counting each bank's distinct
singing modes as castable voices, plus opt-in paid banks and a train-your-own path:

| Bank | Modes → castable voices | Terms that matter | Vocoder |
|---|---|---|---|
| Lem the Shapeshifter DS 2.5 (wik_wav), male baritone, EN/JA/PL | Civet, Phascogale (bright/high larynx), Quoll (dark/low larynx) → 3 | commercial OK; credit voicebank name; **religious + political allowed**; NFT banned | OpenVPI PC-NSF-HiFiGAN 2025.02 (output explicitly commercial-OK; user downloads) |
| Hoshino Hanami DS v1.0 (Lotte V), feminine ~F3–A5 | Root, Fragrance (power), Nectar (soft) → 3 | credit "Lotte V"; **no political; religious OK but not "proselytizing"** | bundled AI❤dolGAN (CC BY-NC-SA, commercial output unstated) |
| LEONA DS v0.0.1b beta (Lotte V), feminine | Core, CatNip, CatNap → 3 | same as Hanami; beta | same as Hanami |
| CHiAKi v1.7 (chiakic), 28 languages | 1 | commercial OK; credit "Vocal: CHiAKi (DiffSinger)"; terms page shows 2 November 2026 revisions | chiaki_vocoder (Apache-2.0) |

→ **10 castable voices free**; plus catalog entries for paid-license banks (TIGER v106 male A2–C#5,
Miyo mezzo, Peiton tenor) castable only after the user records a license attestation → **13**. Banks that
ban religious content (Laru Mine, KYANN, Nishiren Gard, AI星音ユウ) are listed as excluded with reason.
Later milestone: `ei voices train` recipe from commercially-usable corpora (Lem Singing Corpus CC BY 4.0;
Project AI❤dol English CC-BY-SA 4.0) so users can grow the bank, including their own voice.

- Shipped catalog `infrastructure/voice_bank/catalog.toml`; user catalogs merged from `EI_VOICE_CATALOGS`.
- Entry fields (from the research): id/name/version/developer, `homepage_url`, `terms_url`,
  `terms_snapshot_sha256` + `terms_retrieved` + `terms_last_updated`; languages (trained vs cross-lingual,
  hours), English phonemizer; voice {presentation, `hard_range`, `safe_range`, classification, styles,
  modes}; ds format {acoustic, variance, pitch, duration, multi-speaker}; vocoder {name, bundled,
  license, `output_commercial`: yes/no/unstated}; `commercial` {free | paid_license | permission |
  forbidden}; `credit` {required, template}; `content_restrictions` {religious: allowed |
  no_proselytizing | banned | unstated, political, hate, explicit, nft}; redistribution {bundle, mirror,
  user_must_download, accept_terms_gate}; `evidence[]` {claim, url, tier, date}; `review` {verified_by, date};
  sha256 of every checkpoint (torch checkpoints are pickles → unpinned refused).
- **Fail-closed casting policy:** a voice is release-eligible only when `commercial` is `free` (or
  `paid_license` with an attestation), the vocoder's `output_commercial` is `yes` (an `unstated` vocoder
  requires a recorded human sign-off or a swap to the OpenVPI vocoder — spike A tests whether Lotte V
  banks render with it), and no content restriction conflicts with the album. Religious genre profiles
  (worship/CCM, hymn, gospel) or a concept tagged religious exclude `no_proselytizing` and `banned` banks;
  political concepts exclude Lotte V banks. A terms page whose snapshot hash changed since review marks
  the voice "needs re-review" (CHiAKi). Credit templates flow into every recording's metadata.
- `ei voices list | show | install <id> | add <path> | attest <id>`: `install` prints the terms URL and
  the local folder to place the files in, then verifies checksums — the user downloads and accepts terms
  themselves; `add` validates an `ei-voicebank.toml` beside a user's own bank; `attest` records a paid
  license or a human terms review.
- **Casting** (`cast` stage, deterministic `VoiceCaster`): after the tracklist, choose a voice per
  song from installed voices that (a) are license-eligible for this run (release mode ⇒
  `commercial_use = true`, content restrictions vs explicit/genre), (b) match the tracklist's
  requested part/style, (c) prefer album consistency (one lead voice unless the concept calls for
  several). Melody is then composed inside the cast voice's `safe_range`. Credit lines flow into
  release metadata. `VOICEBANK_LICENSE_UNVERIFIED` / `NO_ELIGIBLE_VOICE` fail closed.

## Stage plan (`services/album_recipes.py`)

M = model, D = deterministic, R = render. Per-song stages skip stored songs, redraft once with findings,
then fail `ALBUM_<STAGE>_INVALID`.

| # | Stage | Type | Output |
|---|---|---|---|
| 1 | `concept` | M | `concept.md` (JSON: arc, themes, palette, sequencing intent) |
| 2 | `tracklist` | M | `tracklist.md` (per song: title, premise, form, key, mode, bpm, meter, seconds, arousal, voice request) |
| 3 | `cast` | D | `cast.json` (voice per song + credit lines) |
| 4 | `lyrics` | M/song | `lyrics/song_NN.json` (syllabified) |
| 5 | `harmony` | M/song | `harmony/song_NN.json` (form, bars, chord symbols) |
| 6 | `melody` | M/song | `score/song_NN.json` **source of truth** + `.musicxml` |
| 7 | `engrave` | R | `sheets/song_NN.{ly,pdf,svg}`, `sheets/songbook.pdf` |
| 8 | `arrange` | D (seeded) | `midi/song_NN_{band,vocal}.mid` |
| 9 | `render_band` | R | `stems/song_NN/*.wav` |
| 10 | `sing` | R | `stems/song_NN/vocal.wav`, `qc/vocal_NN.json` |
| 11 | `polish_vocals` | R, gated | `vocal_polished.wav` only if QC passes |
| 12 | `mix` | R | `mix/song_NN.wav` |
| 13 | `master` | R + gate | `masters/song_NN.wav` (24-bit/44.1 kHz), `qc/master_NN.json` |
| 14 | `artwork` | D/R | `release/cover.jpg` 3000×3000 (via `covers/` plugin API) or spec |
| 15 | `package` | D | FLAC, dithered 16-bit WAV, MP3 preview, `manifest.json`, `metadata.json`, `ai_disclosure.json` |

`--no-release` stops after `engrave`. Everything after `melody` reads only `score/song_NN.json`.

## Domain models (`src/engineering_influence/models/music/`, frozen, invariants in `__post_init__`)

`Pitch`, `Duration` (480 PPQ), `TimeSignature`, `KeySignature`, `Tempo`, `Syllable` (stress 0/1/2,
function-word flag, phonemes, vowel), `LyricLine/Section/Sheet`, `Note`, `ChordSymbol` (+`ChordFunction`),
`Measure` (durations sum to bar), `FormSection`, `Score` (monophonic melody; every syllable used once,
in order), `Arrangement/Track`, `VoiceProfile` (hard/safe range, comfort band, passaggio, belt ceiling),
`Voice` + `VoicebankLicense`, `GenreProfile`, `Tessitura`, `RhymeKey/Scheme`, `SongPlan`, `Tracklist`,
`AlbumConcept`, `AudioFacts`, `LoudnessMeasurement`, `ReleaseManifest`, `RecordingMetadata` (ISRC None),
`CompositionMetadata` (ISWC None), `ReleaseMetadata` (UPC None — identifiers never invented),
`AiDisclosure`. Enums (`VoicePart`, `SectionLabel`, `ChordFunction`, `CadenceType`, `RhymeType`,
`AiContribution`) each get a `runtime_checkable` Protocol + entry in `tests/architecture/test_enum_protocols.py`.

## Deterministic checks (`services/music/`; no LLM ever judges rhyme/meter — Plecháč 2026)

Parsers (StoryBibleParser pattern): `TracklistParser`, `LyricSheetParser`, `HarmonyParser`,
`MelodyParser`, `ScoreAssembler` (`SCORE_LYRIC_MISMATCH`). Language: `SyllableStress` (CMUdict variants,
function words → 0 per Rock Corpus), `RhymeKeyFinder` (last **primary**-stressed vowel),
`RhymeClassifier` (perfect/family/additive/subtractive/assonance/consonance, Pattison stability order).

| Check | Blocking | Warning (profile-weighted) |
|---|---|---|
| Lyrics | unparseable; title not in first/last chorus line; syllable count ≠ CMUdict | section stability (even lines, matched lengths, AABB/ABAB vs odd/ABBA); cliché rhymes; AI-tell words; unknown words |
| Prosody (anticipation one subdivision early = on-beat) | in-word stress inversions above threshold; rest inside a word | relative stress mismatch (Hayes & Kaun 1996); content words on strong beats < 60% (Liao 2024: 80.8%); long notes on weak/short syllables; missing sentence-end pause; phrase-final/mid duration ratio < ~2.5 (TeleMelody) |
| Range (vs cast voice) | note outside `hard_range` | outside `safe_range`; tessitura (Titze duration-weighted mean ±1 SD) outside comfort band; passaggio sustains; /i u ʊ/ held high; hook band ≠ 5–7 st; mean interval > 4 st; outward leap far from tessitura centre (von Hippel & Huron) |
| Harmony | unparseable chord | chord tones on strong beats; cadence vs punctuation; chorus not ending on tonic tone; mixture outside profile |
| Form | < 1:30 or > 6:00 | outside profile band (pop 2:30–3:30); first chorus outside 0:30–0:50; vocal entry > ~5 s |
| Album sequence | song count ≠ brief | adjacent keys > 2 steps on circle of fifths; flat arousal arc |
| Vocal QC (polish) | — | notes within 50 cents < 85%; Whisper WER > 15%; speaker-embedding drift vs DiffSinger guide → keep guide |
| Mastering | true peak > −1 dBTP; NaN; clipping; long silence | integrated ≠ −14 ±1 LUFS; album spread > 1.5 LU; short-term max > −8 LUFS (over-compressed) |

## Ports and adapters

Ports in `src/engineering_influence/interfaces/`: `PronunciationsInterface`, `GenreProfileLibraryInterface`,
`VoiceBankInterface`, `EngraverInterface`, `ScorePreviewInterface`, `AccompanimentRendererInterface`,
`SingerInterface`, `VocalPolishInterface`, `PitchTrackerInterface`, `LyricTranscriberInterface`,
`SpeakerEmbeddingInterface`, `MixMasterInterface`, `LoudnessMeterInterface`, `AudioInspectorInterface`,
`ToolVersionsInterface`. Pure writers in `services/music/`: `LilyPondSource` (writes `.ly` directly;
never `musicxml2ly`), `MusicXmlWriter` (MusicXML 4.0), `MidiWriter`, `DiffSingerScript` (`.ds`,
ARPAbet → voicebank phonemes), `Humanizer` (microtiming, tempo-dependent swing, velocity round-robin).

Adapters (all via `ProcessRunnerInterface`, injected `importer`/`which`):
`infrastructure/pronunciation/cmu_dict_pronunciations.py` (vendored data),
`infrastructure/engraving/{lilypond_engraver,verovio_preview}.py`,
`infrastructure/synthesis/fluidsynth_renderer.py` (MuseScore_General SF2, MIT, attribution kept),
`infrastructure/singing/{diffsinger_singer,ace_step_polish,vocal_qc_tracker,vocal_qc_transcriber}.py`
(own venvs, pinned commits, setup scripts in `scripts/music/`),
`infrastructure/mastering/{ffmpeg_mix_master,ffmpeg_ebur128_meter,wave_audio_inspector}.py`
(ebur128 gives true peak; pyloudnorm only as test cross-check),
`infrastructure/voice_bank/toml_voice_bank.py`, `infrastructure/music_profiles/toml_genre_profiles.py`,
`infrastructure/covers/square_album_cover.py`.

Selection: `runtime/music_tool_selector.py` (+ `ei doctor --music`), env vars `EI_SINGER`,
`EI_DIFFSINGER_HOME/PYTHON`, `EI_VOICE_CATALOGS`, `EI_VOICES_DIR`, `EI_VOCAL_POLISH`,
`EI_ACESTEP_HOME/PYTHON`, `EI_VOCAL_QC_PYTHON`, `EI_SOUNDFONT`, `EI_FLUIDSYNTH`, `EI_LILYPOND`,
`EI_GENRE_PROFILES`, `EI_MASTER_LUFS` (−14), `EI_MASTER_TRUE_PEAK` (−1.0),
`EI_RENDER_MICRO_USD_PER_SECOND` (0), `EI_RENDER_MAX_SECONDS`. Wire in
`runtime/stage_executor_runtime.py`. Extra `music = ["imageio-ffmpeg", "numpy", "verovio"]`.

Budget: `CostEstimator` multiplies per-song recipes × songs × (1 + repair allowance). Render stages
price pending seconds × rate and raise `SpendConsentNeededError` before rendering (video-stage pattern).
Seeds recorded; write-once artifacts make resumes free.

Docker: new `worker-music` target in `Dockerfile` — `ffmpeg fluidsynth lilypond procps`, sha256-checked
SoundFont + attribution, `HOME=/tmp`, GPL license texts + source offer for bundled binaries. GPU engines
(DiffSinger/ACE-Step) documented as host-run (Apple Silicon MPS/MLX) or a separate GPU worker.

## Milestones (one PR each)

- **M0 Spikes** (results in `docs/research/`; no `src/` merges before): **0** LLM melody writing —
  20 songs through draft harmony/melody prompts vs prototype checks (first-pass & post-repair pass
  rates, listen). **A** vocal chain — English commercial-OK DiffSinger voicebanks, `.ds` from golden
  score, Apple Silicon timing; ACE-Step 1.5 cover mode on the DiffSinger guide (10 songs × 3 seeds:
  ≥85% notes within 50 cents and WER ≤15% in ≥70% of tries, else polish deferred). **B** engraving —
  hand-built lead sheet in LilyPond 2.24 vs 2.26 vs Verovio (chord names, hyphens/extenders, verses, repeats).
- **M1** ADRs 0019 (album kind + score-first), 0020 (license boundary, vendored CMUdict),
  0021 (vocal rendering + QC-gated polish), 0022 (voice bank + casting); research notes
  (`docs/research/album-prosody-and-rhyme.md`, `vocal-ranges.md`, `singing-voicebank-licences.md`,
  `mastering-for-streaming.md`); GPL architecture rule.
- **M2** `models/music`. **M3** CMUdict pronunciations, stress, rhyme. **M4** lyrics parser + check.
- **M5** score parsers + prosody/range/harmony/form checks. **M6** genre profile library + 12 profiles.
- **M7** voice bank registry (4 banks / 10 free voices + 3 paid entries + excluded list with reasons),
  `ei voices` CLI, `VoiceCaster` with the fail-closed license/content policy.
- **M8** LilyPond/MusicXML/MIDI/`.ds` writers with golden snapshots (public-domain *Amazing Grace*/New Britain).
- **M9** the kind: `BookKind.ALBUM`, brief contract, `CreateRun`, CLI, estimator, error codes, snapshots,
  publish/KDP paths refuse albums (`RUN_KIND_UNSUPPORTED`).
- **M10** `concept` + `tracklist` + `cast`; album stages wired to `StageGuidanceInterface`/`read_skill`;
  `examples/album/skills.sh` + skill map in docs; `ei doctor --music` craft-skill warning. **M11** `lyrics`. **M12** `harmony` + `melody`.
- **M13** `engrave`. **M14** `arrange` + `render_band`. **M15** `sing` + spend pricing.
- **M16** vocal QC + `polish_vocals`. **M17** `mix` + `master` + mastering gate.
- **M18** `artwork` + `package` (manifest: git commit, tool versions, sha256s, QC, AI disclosure,
  voice credits, human listen-through block `false`; no upload).
- **M20 (later)** `ei voices train` recipe from CC BY / CC-BY-SA singing corpora (incl. the user's own voice).
- **M19** `worker-music` image, CI `toolchain-music` job, `docs/ALBUMS.md`, update `docs/INTERACTIONS.md`,
  `TROUBLESHOOTING.md`, `CONFIGURATION.md`, `WORKER_IMAGE.md`, `THREAT_MODEL.md` (pickled checkpoints,
  foreign venvs), `README.md`/`AGENTS.md` purpose lines, `llms.txt`, `properdocs.yml`.

Every PR: `changelog.d/` fragment, `move_map.toml` entries, prompt templates pinned in
`tests/fixtures/prompt_templates.lock.toml` + listed in `tests/e2e/test_distribution.py`
(`album_concept`, `album_tracklist`, `album_lyrics_song`, `album_lyrics_repair`, `album_harmony_song`,
`album_melody_song`, `album_score_repair`), docs in BLUF + Feynman/Daniel style.

## Verification

- Gate commands per AGENTS.md: ruff, `uv run lint-imports`, bandit, mypy `--strict`, pytest at 100%
  branch coverage, `uv lock --check`; run `-m distribution` locally when adding shipped files.
- Unit: fakes for every port; Hypothesis properties for `Score`/`Measure`/`Tessitura`, metric grid, rhyme keys.
- Golden snapshots for `.ly/.musicxml/.mid/.ds` (`EI_UPDATE_CONTRACTS=1`).
- `toolchain` marker: LilyPond renders golden lead sheet (pdfplumber finds lyrics + chord names);
  FluidSynth WAV length within 50 ms of score; ffmpeg mastering of pink noise hits −14 ±0.5 LUFS,
  TP ≤ −1 dBTP, cross-checked with pyloudnorm.
- New `music` marker (deselected by default) runs real DiffSinger/ACE-Step.
- End-to-end: `ei book create --kind album --songs 3 --genre pop "..."` on a Mac with a voice
  installed → listen to masters, open `songbook.pdf`, inspect `release/manifest.json` and
  `ai_disclosure.json`; `--no-release` run in CI with deterministic executor.

## Risks

1. LLM melody quality (biggest) — harmony-before-melody, checks + repair, fallback stress/chord-tone search.
2. Only 4 free English commercial-OK voicebanks exist (10 voices via modes); terms drift (CHiAKi
   revised twice in November) — terms snapshots + re-review flag; Lotte V vocoder output terms unstated;
   "no proselytizing" clause on Hanami/LEONA matters for worship albums (fail closed). Not legal advice:
   docs tell the user to review each bank's terms before release.
3. ACE-Step adherence unverified; may change timbre — fingerprint + pitch + WER gate, fallback to guide.
4. Distributor AI policies shift (Bandcamp bans; DistroKid/Spotify require credits) — honest disclosure.
5. Fully automatic ⇒ weak copyright — documented, not promised.
6. Storage (stems) — S3/file store required. 7. Bundled GPL binaries in image — license texts + source offer.
8. −14 LUFS is Spotify's playback reference, not a mandate — don't over-compress.
