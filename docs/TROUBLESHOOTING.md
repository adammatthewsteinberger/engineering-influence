# Troubleshooting

**BLUF:** Ask the machine first: `ei doctor --ready` checks the extras, a book's build tools (not an album's, which
`ei book create` checks before it saves an album run), the author profile, the local model (when `EI_STAGE_EXECUTOR` is
`local`) and the search, and says what to do about each failure. It makes one tiny request to the local model and one
real search request, and it does not look at the database or the broker. If the machine is fine and the stack is not,
find the symptom in the table below; the rows about the stack assume you ran `set -a; . examples/.env; set +a`.

## Ask before you guess

> **Daniel:** Something failed and I have forty log lines. I do not know where to start.
>
> **Professor Feynman:** A car will not start. What is the first thing a mechanic does?
>
> **Daniel:** Plugs in the diagnostic computer.
>
> **Professor Feynman:** Ask the machine. `ei doctor --ready` is yours: one line per thing a book needs, `ok` or
> `FAIL`, and each `FAIL` says what to do. It finds the author profile you forgot and the TeX tool that is missing
> before you spend an hour on a log.
>
> **Daniel:** And if it all says `ok` and the stack still misbehaves?
>
> **Professor Feynman:** Then the machine is fine and the fault is elsewhere. The doctor checks this computer's
> own files and tools, the local model and the search, and not the stack: it does not look at the database or the
> broker. Look your symptom up below, and collect the evidence the last section lists before you ask for help.
>
> **Daniel:** Doctor for the machine, the table for the stack, and the evidence block for a bug report.


Find the symptom, then the cause. Commands assume you ran `set -a; . examples/.env; set +a`.

| Symptom | Cause | Fix |
|---|---|---|
| `docker compose` says `set POSTGRES_PASSWORD in examples/.env` | Compose has no default credentials by design | `sh examples/up.sh` generates `examples/.env`, or copy `.env.example` and fill every blank |
| `error: required secret EI_DATABASE_URL is not configured` (exit 2) | `ei serve` fails closed without settings | Export the variables in [CONFIGURATION.md](CONFIGURATION.md#running-the-stack) |
| API or worker exits with `the database schema is not at the latest revision` | The database was never migrated, or a new release added migrations | Run `ei db upgrade` (compose does this in its `migrate` service), then start the process |
| `ei run resume` prints `ConnectionError while talking to the stack` | The broker was unreachable after the run was un-parked, so its stage was not queued | Run the same command again: resuming a running run queues its stage |
| `ei run …` prints `error: run 'x' is already completed` (exit 1) | Completed and failed runs cannot be resumed or cancelled | Nothing to do; a cancelled run can be cancelled again, which changes nothing |
| `ei db upgrade` prints `cannot reach or migrate the database (OperationalError)` | The URL is wrong or the database is down; the message never includes the password | Check `EI_DATABASE_URL` and that Postgres is reachable from where you run it |
| `ei serve api` or `worker` prints `needs the api and runtime extras`; `ei serve mcp` names the `mcp` and `runtime` extras | Optional dependencies missing | `pip install "engineering-influence[api,runtime]"` (or `[mcp,runtime]`), or `uv sync` with those extras |
| `ei book …` prints `book commands need the publishing extra`; `ei book create` prints `book create needs the runtime and publishing extras` | Pillow, numpy and the PDF libraries are optional | `pip install "engineering-influence[publishing]"` (and `[runtime]` for `book create`) |
| `ei book create` stops at once with `already exists and is not an empty folder` (exit 2) | `--out` holds something, and a book is written only into a new or empty folder | Choose a new `--out`. To keep a run you were resuming, `--out NEW_FOLDER --state-dir OLD.state --resume` |
| `ei book create` exits 1 and prints `issue: stage-failed: …the book 'SLUG' did not build…`, naming a step or tool | The `build` stage could not make the PDF or EPUB, usually because a TeX tool is not installed. Every chapter was still written and is in `--out` | `ei doctor --ready` lists each missing tool. Install it. **A failed run is final: `--resume` does not retry it.** Build the exported project with `ei book --root OUT build SLUG` (or `publish`), or start a new run with a new `--out`. Rebuilding the export has not been tried end to end |
| `ei book create` exits 2 and prints `a book needs the author's details to be typeset` (code `AUTHOR_PROFILE_REQUIRED`) | A book needs the author's details to be typeset, and none was named | Pass `--profile FILE` or set `EI_AUTHOR_PROFILE`; `examples/author-profile.example.toml` is a starting point. (`ei doctor --ready` takes `--author-profile`.) |
| `ei book create` exits 3 | The run stopped to ask for more budget. Nothing is lost | Decide, then `ei book create --out DIR --resume --approve-spend` |
| `ei doctor --ready` is all `ok`, but `ei book create` refuses an album at once | `ei doctor --ready` checks a book's tools, not an album's. Before it saves an album run, `ei book create` checks LilyPond, and for a release FluidSynth with a SoundFont, DiffSinger (its checkout and Python) and ffmpeg | Install or point at the program the error names: `ENGRAVER_NOT_FOUND`, `RENDERER_NOT_FOUND`, `SINGER_NOT_FOUND` or `MASTERING_NOT_CONFIGURED` below |
| `ei doctor --ready` fails `local: server` | Ollama is not running at `EI_LOCAL_URL` | Start Ollama, or set `EI_LOCAL_URL`; see [LOCAL_MODEL.md](LOCAL_MODEL.md) |
| `ei doctor --ready` fails `local: context` | The server loaded the model with fewer than 131,072 tokens | Set `OLLAMA_CONTEXT_LENGTH=131072` where you start Ollama and restart it |
| `ei doctor --ready` prints `FAIL searxng at its default address: search: …` | Nothing answered a real test search at `http://127.0.0.1:8888`, or at the `EI_SEARXNG_URL` or Brave you set | Start the SearXNG in `examples/searxng/` (see [RESEARCH.md](RESEARCH.md)) or set `EI_SEARXNG_URL` or `BRAVE_SEARCH_API_KEY` |
| `ei doctor --ready` prints `FAIL install: tool <name>` or `FAIL install: extra <name>` | The build stage needs that tool, or the run needs that extra | Install it; [WORKER_IMAGE.md](WORKER_IMAGE.md) lists the TeX packages |
| `ei doctor --ready` fails `local: model` or `local: answers` | The model is not pulled, or it returned an empty answer | `ollama pull gpt-oss:20b`; see [LOCAL_MODEL.md](LOCAL_MODEL.md) |
| API will not start; mentions API keys | `EI_API_KEYS` unset or a key shorter than 24 characters | `openssl rand -hex 24` per key |
| `401 UNAUTHORIZED` | Missing or wrong key | `Authorization: Bearer $EI_API_KEY` or `X-API-Key`; the key is the one in `EI_API_KEYS` |
| `429 RATE_LIMITED` | Budget spent (default burst 30, 10 per second) | Back off; raise `EI_RATE_BURST` / `EI_RATE_PER_SECOND` for trusted clients |
| `422` on `POST /v1/pipelines` | A required field is missing or a stage name is unknown; the answer names the valid stages | Valid stages: `thesis book novel screenplay hub spokes distribution publish` |
| `GET /health/ready` returns 503 | A dependency is unreachable; the body never says which | Read `/metrics` (needs a key) and the API log |
| `Connection refused` on port 8000 | Stack not up, or `EI_API_PORT` changed | `docker compose -f examples/docker-compose.yml --env-file examples/.env ps` |
| Postgres container unhealthy, exits at start (Postgres 18 image) | The volume is mounted at `/var/lib/postgresql/data`; 18+ images keep a versioned directory under `/var/lib/postgresql` | Mount `/var/lib/postgresql` (the shipped compose file does) and delete the old volume: `sh examples/down.sh --volumes` |
| A job sits in `engineering-influence.jobs.dead` | The job was malformed or failed; nothing retries it | Inspect it in the RabbitMQ UI or `rabbitmqctl`, fix the cause, republish by hand |
| A stage ran twice | At-least-once delivery: the worker died between the ledger write and the acknowledgement | Make downstream consumers idempotent on `job_id` |
| Pipeline stops at `gate.awaiting` | A human gate (or a rejecting gate) parked it; no endpoint resolves gates yet | Not recoverable through the API yet |
| MCP host shows no tools | It launched the wrong command or directory | Run `uv run python examples/mcp/client.py` to prove the server; give the host the same command and `cwd` |
| Webhook receiver answers 401 | Wrong secret, body re-serialised before verifying, or clock skew over 300 seconds | Sign and verify the **raw bytes**; sync the clock |
| Webhook receiver answers 409 | Replay: the same signature arrived twice | Expected on retries after your `2xx`; treat as already processed |
| `ModuleNotFoundError: mcp.server.mcpserver` | You installed `mcp` 1.x with this release | This project needs `mcp>=2,<3`; `pip install -U "mcp>=2,<3"` |
| `ruff`, `mypy` or `pytest` not found | Wrong extras | `uv sync --extra test --extra runtime --extra dev --extra publishing` |
| Coverage drops below 100% only for `book_cli` / `serve_cli` | Child-process coverage not enabled (pytest-cov 7+) | Keep `patch = ["subprocess"]` and `parallel = true` in `[tool.coverage.run]` |
| Pushed a Dependabot-style commit and `provenance` fails | The commit has no `Made-With:` trailer | `vibey-gh install` adds the commit hook; amend the commit message |

## Errors you will see, by their code

Each code is in the message the command prints, in the form `error: <message>`, or in the response body of the API.
Codes shown here are the ones a person is likely to meet. The snapshot `tests/contracts/snapshots/error_codes.json`
holds every code the source can raise, a code built while it runs (such as `SCREENPLAY_BEATS_INVALID`) or passed in
by a caller (such as `MCP_AUTH_REFUSED`) included, and most of the ones not shown here are internal (stage plumbing,
job payloads, recorded cassettes) and need no action from you. [INTERACTIONS.md](INTERACTIONS.md#error-codes) lists
them all with their HTTP statuses.

| Code | The message says | What to do |
|---|---|---|
| `BRIEF_UNREADABLE` | `cannot read FILE: …` | `ei run create` could not open the brief file. Check the path and that the file is readable |
| `CONTENT_LEVEL_NOT_ALLOWED` | `the brief asks for violence X, but PROVIDER/MODEL is recorded as allowing up to Y` (or the same for `heat`, or that no ceiling is recorded) | The model's usage policy does not allow the content level the brief asks for. Lower the level, or use a model whose recorded ceiling allows it. The message names the policy page to read |
| `EXPORT_TARGET_NOT_EMPTY` | `FOLDER already exists and is not an empty folder; choose a new or empty --out` | `ei book create` writes the book only into a new or empty folder. Choose a new `--out`; see the `--out` row above |
| `CONTEXT_TOO_LARGE` | `the style, grounding, beats and instruction alone need N input tokens and only M are available` | The fixed parts of a chapter's prompt do not fit the model's window. Shorten the author's own material, or use a model with a larger window |
| `DATABASE_UNAVAILABLE` | `cannot reach or migrate the database (ErrorType)` | The database is down or the URL is wrong; the message never includes the password. See the database row above |
| `EXPORT_NAME_CLASH` | `two artifacts of run R would be written to P` | Two stored files map to one path. Not expected in a normal run; report it with the run id |
| `LOCAL_SERVER_UNREACHABLE` | `nothing answers at URL` | The local model server is not running at `EI_LOCAL_URL`. Start Ollama, or see [LOCAL_MODEL.md](LOCAL_MODEL.md) |
| `MODEL_REJECTED` | `the model server rejected the request (STATUS, CODE): MESSAGE` | The server refused the call. The status and the server's own message say why: often a wrong model name, or a key the provider does not accept |
| `PATH_ESCAPE` | `path is outside the permitted directory` | A path given to a tool is outside the folder it may use. Give a path inside that folder |
| `PRICING_REQUIRED` | `a strict release needs the author's pricing: add a [pricing] table …` | `--strict-release` needs `[pricing]` in the author profile. Add it, or drop `--strict-release` |
| `RUN_HAS_NO_ARTIFACTS` | a run that stored nothing cannot be exported | The run failed before it stored anything. Read its `issue:` lines; a new run is the way forward |
| `STAGE_MODEL_NOT_CONFIGURED` | `EI_STAGE_EXECUTOR=model needs NAME` | Name what the model executor needs: a profile, a catalog or a model. See [MODEL_PROFILES.md](MODEL_PROFILES.md) |
| `STAGE_MODEL_PROFILE_UNKNOWN` | `no profile named NAME in FILE (it has: …)` | The profile you named is not in that file. Use one of the names it lists |
| `STAGE_MODEL_KEY_IN_CLEAR` | `profile NAME would send its key over plain http to another host` | A profile would send its key unencrypted to another machine. Use `https`, or a local address |
| `SCHEMA_OUT_OF_DATE` | `the database schema is not at the latest revision; run ei db upgrade` | Run `ei db upgrade` |
| `TOOL_URL_REFUSED` | the address was refused by the URL policy | A remote tool server must be a public `https` address. See [TOOL_LOCK.md](TOOL_LOCK.md) |
| `TOOL_ENV_MISSING` | `the environment variable NAME is not set` | Set the variable the tool server's configuration names, then start again |
| `SANDBOX_UNAVAILABLE` | `this system has no native sandbox for MCP servers ...` | Install bubblewrap on Linux (`bwrap` on the path); macOS ships `sandbox-exec`. A locked server is not started without one |
| `WEBHOOK_TARGET_REJECTED` | `webhook destination refused: REASON` | The webhook's address was refused: it must be public `https` |
| `SKILL_IMPORT_TOO_LARGE` | `the chosen text is N characters and a part holds at most M; choose sections with --section` | Pick fewer reference sections with `--section`. The message lists each section and its length |
| `SOURCE_TOO_COMPLEX` | `the page nests elements more than N deep` | A fetched web page is too deeply nested to read safely. The research stage skips it; no action needed |
| `SOURCE_EMPTY` | `the source folder ... has no readable source files` | A screenplay's source folder holds no `.md` or `.txt` files. Put the manuscript files in it (ADR 0017) |
| `SOURCE_FOLDER_MISSING` | `the source folder ... does not exist` | The path given for the source folder is wrong. Check it |
| `SOURCE_TOO_LARGE` | `source file ... is over 2000000 bytes; split it` | A source file is larger than the limit. Split it into several files in the folder |
| `STAGE_OUTPUT_INVALID` | `beats: the beat sheet needs the fifteen beats in order ...` | A stage's answer broke a format rule. A screenplay architecture stage (anchors, audit, beats, scene cards, visual grammar) and an album's `concept` and `tracklist` stages get one repair call that is told the problems; if that also fails, the stage stops with its own code below (`ALBUM_CONCEPT_INVALID` or `ALBUM_TRACKLIST_INVALID` for the album's two). Other stages stop at once. The engrave stage uses it when LilyPond rejects a song (`LilyPond could not engrave song 3:` and the end of its log; that fails every time, so a re-run does not help). The `package` stage uses it when ffmpeg cannot encode a master (`song 3: ffmpeg could not make the flac`, with the end of its log), and the `artwork` stage when Pillow is not installed (`pip install 'engineering-influence[publishing]'`). The `render_band`, `sing` and `mix` stages use it when FluidSynth, DiffSinger or ffmpeg fails on a song (the message names the song and ends with the tool's log). The `master` stage uses it when a song cannot be measured, or when the mastering gate blocks it: `MIX_SILENT`, `NON_FINITE` or `LONG_SILENCE` in the mix, or `NON_FINITE`, `LONG_SILENCE`, `CLIPPING` or `TRUE_PEAK` in the master (`song 3 cannot be mastered:` and one line per problem). Read the named problems; a re-run of the stage asks again |
| `SCREENPLAY_ANCHORS_INVALID`, `SCREENPLAY_AUDIT_INVALID`, `SCREENPLAY_BEATS_INVALID`, `SCREENPLAY_SCENE_CARDS_INVALID`, `SCREENPLAY_VISUAL_GRAMMAR_INVALID` | `beats: the beat sheet needs the fifteen beats in order ...` | The named stage's answer still failed its checks after the repair call. The message names the problems left; fix the source or the bible, then re-run the stage |
| `ALBUM_CONCEPT_INVALID`, `ALBUM_TRACKLIST_INVALID` | `concept: ...` or `tracklist: ...` and up to five problems | The album's concept or tracklist still failed its checks after one repair call. The message names the problems left. An unknown genre is not repaired: it stops at once with `GENRE_UNKNOWN`. The run is failed and final; start a new run, changing the brief if the problems come from it |
| `SCREENPLAY_NO_TITLE` | `the title page must name the title` | A screenplay's title page has no `Title:` line. Add one to the screenplay settings |
| `SCREENPLAY_NO_SCENES` | `a screenplay has at least one scene` | The screenplay has no scenes to join. Check the drafted scenes |
| `ALBUM_HARMONY_INVALID` | `song 3: the harmony is 40 bars, which runs 107 seconds; the song should run between 160 and 240 seconds, which is about 75 bars` | A song's chords still failed their checks after one repair call: the sections are not the form the tracklist chose, the song is not about as long as the tracklist planned, a chord does not fit the grid of a 64th note (three chords to a 4/4 bar), too many chords leave the key for the genre, or a section has more syllables than its bars can hold. The message names the song and the problems left. The run fails; songs already kept stay stored in it. Change the idea or the concept so the song can meet the checks, and start a new run |
| `ALBUM_LYRICS_INVALID` | `song 3: the title is 'X' but this song's title is 'Y'` | A song's words still failed their checks after one repair call: the title is not the tracklist's, the sections do not follow the song's form (a form's intro and outro are played, not sung), or a word has a syllable count the dictionary does not allow. The message names the song and the problems left. The run fails; songs already kept stay stored in it. Change the idea or the concept so the song can meet the checks, and start a new run |
| `ALBUM_MELODY_INVALID` | `song 3: the melody does not sing the lyrics: it carries 118 syllables and the lyrics have 120` | A song's tune still failed its checks after one repair call: it does not sing every syllable once, in order, a note is a length the sheet music cannot write, a rest falls inside a word, the stressed syllables of a word land against the beat, or a note is outside what the cast voice can sing. The message names the song and the problems left. The run fails; songs already kept stay stored in it. Change the idea or the concept, or cast another voice, and start a new run |
| `ENGRAVER_NOT_FOUND` | `LilyPond ('lilypond') is not installed: install it (brew install lilypond, apt install lilypond) or set EI_LILYPOND to its path` | The engrave stage, or the check that runs before an album run is saved, could not find LilyPond, the program that engraves the sheet music. It runs as a separate program and is not part of the package. Install it, or set `EI_LILYPOND` to its path, and run again; the run that hit it is failed and final, but everything it made is written to `--out`, so start a new run once LilyPond is installed |
| `RENDERER_NOT_FOUND` | `FluidSynth ('fluidsynth') is not installed: install it (brew install fluid-synth, apt install fluidsynth) or set EI_FLUIDSYNTH to its path` | The `render_band` stage, or the check that runs before an album run that asks for the release is saved, could not find FluidSynth, the program that plays the band's MIDI parts to sound, or a SoundFont for it to play them with. Both are separate from the package, which bundles neither. Install FluidSynth, or set `EI_FLUIDSYNTH` to its path, and set `EI_SOUNDFONT` to a General MIDI `.sf2` file (`apt install fluid-soundfont-gm` puts one in `/usr/share/sounds/sf2`); a run that hit it is failed and final, so start a new run once both are in place |
| `SINGER_NOT_FOUND` | `DiffSinger is not set up: set EI_DIFFSINGER_HOME to a checkout of it (github.com/openvpi/DiffSinger) that holds scripts/infer.py` | The `sing` stage, or the check that runs before an album run that asks for the release is saved, could not find DiffSinger, the singing engine, a Python to run it with, or the voicebank of a song's cast voice. The check before the run is saved looks only for the checkout (its `scripts/infer.py`) and the Python; a missing voicebank is found only when the `sing` stage reaches the song, after the earlier stages have run. All are separate from the package, which bundles none. With `EI_SINGER=onnx` the message names what is missing: set `EI_VOICEBANKS` to the folder of banks, `EI_SINGER_PYTHON` to an interpreter with `onnxruntime`, `numpy` and `pyyaml`, and place the bank's folder, as its maker ships it, at `<EI_VOICEBANKS>/<bank id>`; a message that the renderer is lost means the install is damaged, so reinstall the package. It is also raised when `EI_SINGER` names neither `diffsinger` nor `onnx`. For DiffSinger, set `EI_DIFFSINGER_HOME` to a checkout of DiffSinger, set `EI_DIFFSINGER_PYTHON` to the interpreter of the environment it was installed in, and place the voicebank's acoustic experiment at `<checkout>/checkpoints/<bank id>` and its variance experiment at `<checkout>/checkpoints/<bank id>_variance` (`ei voices show <id>` gives the bank maker's page to get it from, and its terms page). It is also raised, whenever the stage executors are built and so for a run of any kind, when `EI_RENDER_MICRO_USD_PER_SECOND` is not a whole number. The run that hit it is failed and final, so start a new run once it is set up |
| `VOCAL_TOOL_NOT_FOUND` | `the vocal polish program is not set up: set EI_VOCAL_POLISH to a program that re-renders a vocal` | The `polish_vocals` stage found `EI_VOCAL_POLISH` set but could not find the program it names, or could not find the checks program `EI_VOCAL_QC` (the message says which). Polishing is optional: with `EI_VOCAL_POLISH` unset every song keeps its sung guide. Set both to programs that follow the contract in `docs/ALBUMS.md`, or unset `EI_VOCAL_POLISH`, and run again; the run that hit it is failed and final, so start a new run |
| `MASTERING_NOT_CONFIGURED` | `ffmpeg ('ffmpeg') is not installed: install it (brew install ffmpeg, apt install ffmpeg), pip install 'engineering-influence[audiobook]' for a bundled one, or set EI_FFMPEG to its path` | The `mix` or `master` stage, or the check that runs before an album run that asks for the release is saved, could not find ffmpeg, which sums the stems and reads and sets the loudness. Install it, install the `audiobook` extra (it bundles one), or set `EI_FFMPEG` to its path. It is also raised, whenever the stage executors are built and so for a run of any kind, when `EI_MASTER_LUFS` is not a number from -30 to -5 or `EI_MASTER_TRUE_PEAK` is not a number from -6 to 0. The run that hit it is failed and final, so start a new run once it is set up |
| `SCREENPLAY_SCENE_INVALID` | `scene N must be exactly one scene heading and its elements` | A drafted scene holds more than one scene heading. Split it or redraft it |
| `RUN_MODE_UNKNOWN` | `a book run is a book or an audiobook, not 'x'` | The `--mode` is not `book` or `audiobook`. Use one of those |
| `NARRATION_FAILED` | `the narrator could not read a segment: ...` | The local voice engine could not narrate a piece of text: the `kokoro-onnx` package or a model file is missing (`uv sync --extra audiobook`, and download `kokoro-v1.0.onnx` and `voices-v1.0.bin` into `EI_NARRATOR_MODELS`), or the `kokoro` engine is missing (the `audio` extra on an Apple Silicon Mac), it exited with an error, or it wrote no audio. The message names the cause |
| `AUDIOBOOK_ENCODE_FAILED` | `NAME could not be encoded: ...` | ffmpeg could not make an MP3 or the M4B. It is reported as an `AUDIOBOOK_PACKAGE_FAILED` issue and the book is unaffected; install ffmpeg (the `audiobook` extra brings one, or `brew install ffmpeg`) and run `ei book create --mode audiobook --source DIR` |
| `PRONUNCIATIONS_INVALID` | `the pronunciation file PATH is not usable: ...` | `EI_NARRATOR_PRONUNCIATIONS` names a file that is missing or is not TOML with a `[pronunciations]` table of text to text |
| `VIDEO_PROVIDER_UNAVAILABLE` | `the video provider 'veo' needs EI_OPENROUTER_API_KEY and is one of: openrouter` | `EI_VIDEO_PROVIDER` names a provider this build does not have, or names `openrouter` without `EI_OPENROUTER_API_KEY`. Set the key, or unset `EI_VIDEO_PROVIDER` so the screenplay makes no video |
| `VIDEO_GENERATION_FAILED` | `the video service ended job ... as 'failed' for shot N` | The hosted model failed, was cancelled or expired a shot's job. The run stops; `--resume` keeps the shots already made and asks again only for the rest |
| `VIDEO_REJECTED` | `the video service rejected the request (400): ...` | The hosted service refused a shot's request, for example a prompt or length it does not accept. The message gives its reply; change the shot before trying again |
| `STOP_STAGE_UNKNOWN` | `a screenplay run has no stage 'x' to stop after` | The `--stop-after` stage name is not a stage of that kind of run. Use a stage name from the plan, such as `scene_cards` |
| `SHOOTING_LOCK_UNREADABLE` | `the shooting script lock is unreadable: ...` | The previous shooting script lock the run was given is not a version 1 lock file, or one of its scenes has a bad number. Re-export the lock from the run that made it |
| `SCENE_CARDS_UNREADABLE` | `the scene cards have no '## S01 ·' card` | The scene cards from the architecture stage cannot be read: a card has no `**Beat:**` field, no `**Sources:**` field of source numbers, or there are no cards at all. Re-run the scene-cards stage |
| `SCREENPLAY_NO_SOURCES` | `a screenplay run needs a source folder, given with --source` | A screenplay is written from the author's source files, so the run needs `--source DIR`. Give the folder and start again |
| `BIBLE_FOLDER_MISSING` | `the bible folder ... does not exist` | The screenplay's bible folder is not where it was pointed. Check the path (ADR 0018) |
| `BIBLE_CARD_INVALID` | `kind/id.md: its front matter ...` | A bible card must open with a `+++` line, hold TOML, close with a second `+++` line, and use a lowercase kind folder and id file name (ADR 0018) |
| `BIBLE_SCHEMA_INVALID` | `bible.toml holds only a [required] table ...` | `bible.toml` may hold only a `[required]` table that maps each kind to a list of key names |
| `LYRICS_UNPARSEABLE` | `the lyrics cannot be read: ...` | The model's lyric reply was not a JSON object with a `title` and `sections`, a section label was not one of intro, verse, pre_chorus, chorus, bridge or outro, a line had no words, or a token had digits and no letters. Write numbers out as words. The stage redrafts once with this message before it fails |
| `HARMONY_UNPARSEABLE` | `the harmony cannot be read: ...` | The model's chord reply was not a JSON object with `sections`, a section label was unknown, a bar was not a chord or a list of chords, the chords in a bar could not share it evenly, or a chord symbol was not one the lead sheet uses (root, a quality such as m7 or sus4, and an optional /bass). The stage redrafts once with this message before it fails |
| `MELODY_UNPARSEABLE` | `the melody cannot be read: ...` | The model's melody reply was not a JSON object with `notes`, or a note had a pitch that is not a name like C#4, a `start` or `beats` that is not a number of quarter notes, a length of zero or less, a start before the song, or a syllable number that is not a whole number. The stage redrafts once with this message before it fails |
| `SCORE_LYRIC_MISMATCH` | `the melody does not sing the lyrics: ...` | The melody does not sing the lyrics: the syllable numbers on the notes are not 0, 1, 2 ... in order, each on one note, or their count differs from the lyric's syllables. The message gives both counts. The stage redrafts once with this message before it fails |
| `SCORE_INVALID` | `the score is not valid: ...` | The lyrics, chords and melody do not fit together as a score: notes overlap or run out of order, notes or chords run past the last bar of the form, or the first note carries no syllable. The stage redrafts once with this message before it fails |
| `SCORE_UNWRITABLE` | `the score cannot be written out: ...` | A score could not be turned into a lead sheet, a MusicXML or MIDI file, or a DiffSinger script. Either a note or rest has a length that is not a multiple of a 64th note (30 ticks), because triplets and finer lengths are not supported and are refused instead of rounded; or a sung word is not in the pronunciation dictionary, or is sung in a number of syllables the dictionary does not give it; or the voicebank's phoneme map has no symbol for a phone. The message names the word, phone or length. Re-time the melody, respell the word, or fix the bank's map |
| `GENRE_PROFILE_INVALID` | `the genre profile PATH is not usable: ...` | A genre profile file (a shipped one, or one in a folder named by `EI_GENRE_PROFILES`) is not valid TOML, is missing a key, has a key the profile does not use, or has a value out of range (for example a swing above 1 or a section label that does not exist). The message names the file and the problem |
| `GENRE_UNKNOWN` | `no genre profile named ...` | The brief names a genre that has no profile. The message lists the known ones; add a profile file to a folder named by `EI_GENRE_PROFILES` or pick one of those |
| `NO_ELIGIBLE_VOICE` | `no voice may sing this album: ...` | Every installed voicebank is ruled out by its own terms, for good: it forbids commercial use, its vocoder's output may not be used commercially, or it does not allow this album's religious, political or explicit content (a term the bank does not state counts as not allowed). The message names each bank and why. Add a voicebank whose terms fit, or change the album's content. Attesting cannot fix this |
| `VOICEBANK_LICENSE_UNVERIFIED` | `no voice can sing this album until a person records what is unverified: ...` | A release needs a human to have read each voicebank's terms: a `terms_review` attestation whose hash matches the catalog's terms hash, a `license` attestation for a paid or permission-only bank, and a `vocoder` attestation when the vocoder's output terms are unstated. The message gives the `ei voices attest` line for each. Read the terms at the bank's `terms_url` first; the attestation says you did |
| `VOICEBANK_UNKNOWN` | `no voicebank is named 'x'; ei voices list shows them` | `ei voices show` or `ei voices attest` was given a bank id that is not in the catalog, or an album brief's `voice` names a bank (or a mode the bank lacks) that is not there. Run `ei voices list` for the ids and modes. |
| `VOICEBANK_INVALID` | `the voicebank records in PATH are not usable: ...` | A voicebank catalog file (the shipped one, or one in a folder named by `EI_VOICE_CATALOGS`) or the attestation file is not valid TOML, lacks a required key, names an unknown key, or holds a value the registry refuses (a status that is not one of its allowed words, a hash that is not 64 hex digits, a range whose safe band is outside its hard band). The message names the file and the problem; the attestation file is `EI_VOICES_ATTESTATIONS` |
| `BIBLE_FIELD_MISSING` | `kind/id must set name` | A card lacks a key that `bible.toml` requires for its kind. Add the key to the card |
| `BIBLE_DUPLICATE_ID` | `two cards are kind/id` | Two files in one kind folder share a name, or two cards carry one id. An id is unique within its kind |
| `BIBLE_LINK_UNKNOWN` | `kind/id links to kind: id, which is not a card` | A `[[kind: id]]` link in a card names no card. Fix the id or add the card |
| `BIBLE_KIND_UNSUPPORTED` | `a bible is for screenplay runs only` | `--bible` was given for a book that is not a screenplay. Only `--kind screenplay` takes a bible |
| `BIBLE_REAL_PERSON` | `kind/id is a real person ...` | A card with `real = true` must name its `clearance`, and must not carry a `likeness` or `voice` key (ADR 0018) |

`RUN_KIND_UNSUPPORTED` (HTTP 422) means the run cannot be started as asked. You meet it for an album brief sent to the
REST API, the SDK, the MCP or ACP server or `ei run create`, since only `ei book create` starts an album; for `--no-release`
on anything but an album; for an album given `--source`; for `--mode audiobook` with a screenplay or an album (an
audiobook narrates a finished non-fiction book or novel); and for a shooting script lock, a title file or a previous
shooting script given to a run that is not a screenplay. The message says which.

## Collecting evidence for a bug report

```bash
uv run ei --version
docker compose -f examples/docker-compose.yml --env-file examples/.env ps
docker compose -f examples/docker-compose.yml --env-file examples/.env logs --no-color --tail 100 api worker
```

Logs are JSON lines with a `correlation_id`; search for the id from your `X-Request-ID`.
Secrets are masked by field name, but check before pasting. Report security issues privately
through [SECURITY.md](../SECURITY.md), not in a public issue.
