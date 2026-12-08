# Album Kind, M2 Music Models Implementation Plan

Status: done; historical plan. Current behaviour is in [docs/ALBUMS.md](../../ALBUMS.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** Add the frozen, validated score primitives under `src/engineering_influence/models/music/` that M3 to M7 build on.

**Architecture:** Pure `models` layer (stdlib and other models only, per ADR 0006). One class per file, each with a sibling `interfaces/` file and two `scripts/refactor/move_map.toml` entries. Frozen slotted dataclasses validate in `__post_init__`; enums get a `runtime_checkable` Protocol and an entry in `tests/architecture/test_enum_protocols.py`.

**Spec:** `docs/superpowers/specs/2026-12-06-album-design.md` ("Domain models")

## Global Constraints

- Layer `models`: no imports beyond the stdlib, `errors` and other models; no `pretty`/effectful libraries.
- Every file starts with the Vibey header (`vibey-gh check --apply` adds it); every class has a docstring.
- 100% branch coverage; ruff, mypy `--strict`, `lint-imports` clean.
- Ruling (scope): M2 builds only the primitives M3 to M7 consume. `SongPlan`, `Tracklist`, `AlbumConcept`, `GenreProfile`, `Voice`, `VoicebankLicense`, audio and release models arrive with the milestone that first uses them.

## Review Focus

- `Pitch.parse("C#4")`, `"Db4"`, `"B#3"`, `"Cb4"`, lowercase, empty, `"H4"`, `"C10"`: enharmonic spellings map to the right MIDI number; garbage raises `ValueError`.
- `ChordSymbol.parse("Am7/G")`, `"G/B"`, `"F#m7b5"`, `"Bb"`, `"N.C."`: round-trips through `.text`; unknown quality raises.
- `VoiceProfile` with safe range outside hard range, or low above high: refused.
- `Note` with zero or negative duration, negative start: refused.
- `TimeSignature(4, 3)` (denominator not a power of two) refused; `6/8` has 1440 ticks per bar.

## Types (all in `models/music/`)

| Type | Kind | Fields and behaviour |
|---|---|---|
| `VoicePart` | StrEnum | soprano, mezzo, alto, tenor, baritone, bass |
| `SectionLabel` | StrEnum | intro, verse, pre_chorus, chorus, bridge, outro |
| `Pitch` | frozen | `midi: int` 0 to 127; `name` ("C4" = 60, sharps); `parse(text)` accepts sharps and flats; `semitones_to(other)` |
| `Duration` | frozen | `ticks: int` > 0 at `PPQ = 480`; `beats`; `seconds(tempo)` |
| `TimeSignature` | frozen | `numerator >= 1`, `denominator` in 1,2,4,8,16,32; `ticks_per_bar` |
| `Tempo` | frozen | `bpm: int` 30 to 300; `seconds(ticks)` |
| `KeySignature` | frozen | `tonic` (pitch class, sharps or flats), `mode` major or minor; `sharps` (circle-of-fifths position, negative for flats); `distance(other)` in fifths |
| `Syllable` | frozen | `text`, `stress` 0/1/2, `function_word: bool` |
| `Note` | frozen | `pitch`, `start_tick >= 0`, `duration`, `syllable_index: int or None`; `end_tick` |
| `ChordSymbol` | frozen | `root`, `quality` (allowed set in code), `bass: str or None`; `parse(text)`; `text` |
| `VoiceProfile` | frozen | `part`, `hard_low`, `hard_high`, `safe_low`, `safe_high` as `Pitch`; safe inside hard; `contains_hard(p)`, `contains_safe(p)` |

## Tasks

### Task 1: Pitch, Duration, TimeSignature, Tempo, KeySignature
- [ ] Write `tests/unit/models/music/test_pitch.py`, `test_duration.py`, `test_time_signature.py`, `test_tempo.py`, `test_key_signature.py` with the Review Focus cases and boundary values. Run `uv run pytest tests/unit/models/music -q`; expected: collection errors, modules missing.
- [ ] Implement the five models and interfaces; create `models/music/__init__.py` and `models/music/interfaces/__init__.py`. Run the tests; expected: pass.

### Task 2: Syllable, Note, ChordSymbol, VoiceProfile, VoicePart, SectionLabel
- [ ] Tests first for each (same pattern, including enum Protocol conformance). Expected: fail.
- [ ] Implement with interfaces; add `VoicePart` and `SectionLabel` to `ENUMS` coverage in `tests/architecture/test_enum_protocols.py`. Tests pass.

### Task 3: Registration and gates
- [ ] Add two `[[class]]` entries per class to `scripts/refactor/move_map.toml` (kind `dataclass` or `enum`, layer `models`, `interface_style` `abc` or `protocol`, decision `curated`), then run `vibey-gh check --apply`.
- [ ] Add a `changelog.d/album-music-models.md` fragment.
- [ ] Gates, reading exit codes: `uv run ruff check . && uv run ruff format --check . && uv run lint-imports && uv run mypy --strict src && uv run pytest tests/architecture tests/unit/models -q --cov=engineering_influence.models.music --cov-branch --cov-report=term-missing`; expected: all exit 0 and 100% on `models/music`.
- [ ] Commit by name and push the branch; open the PR stacked on #297.
