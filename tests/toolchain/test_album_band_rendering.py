"""The band is played by the real FluidSynth: the arranged MIDI renders to a WAV that has sound and the song's length.

Run with ``uv run pytest -m toolchain``; a machine without FluidSynth or a General MIDI SoundFont skips it. The first
run of this test was in CI, so its tolerances are set from the spec's target (a WAV within a moment of the score's length)
and the release tail CI measured (see TAIL).
"""

import importlib.util
import io
import os
import shutil
import wave
from array import array
from pathlib import Path

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.music_profiles.toml_genre_profile_library import (
    TomlGenreProfileLibrary,
)
from engineering_influence.infrastructure.process.process_runner import ProcessRunner
from engineering_influence.infrastructure.synthesis.fluidsynth_renderer import FluidSynthRenderer
from engineering_influence.infrastructure.tools.path_executable_finder import PathExecutableFinder
from engineering_influence.models.music.score import Score
from engineering_influence.services.arranger import Arranger
from engineering_influence.services.drum_grooves import DrumGrooves
from engineering_influence.services.genre_profile_parser import GenreProfileParser
from engineering_influence.services.midi_writer import MidiWriter

pytestmark = [
    pytest.mark.toolchain,
    pytest.mark.skipif(shutil.which("fluidsynth") is None, reason="FluidSynth is not installed"),
]

# FluidSynth plays on until every voice has died away, so a stem outlasts the song: CI measured 17.9 s for a 10.7 s song
# (about 7.2 s with FluidR3_GM, pad and reverb tails). The mix stage trims stems to the score's length; the bound is the
# measurement with room, and a render shorter than the song is still refused.
TAIL = 12.0
GOLDEN = Path(__file__).parent.parent / "unit" / "services" / "amazing_grace.py"


def golden() -> Score:
    """The public-domain golden score the writers' tests use."""
    spec = importlib.util.spec_from_file_location("amazing_grace", GOLDEN)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    score: Score = module.amazing_grace()
    return score


def renderer() -> FluidSynthRenderer:
    real = FluidSynthRenderer(
        ProcessRunner(),
        PathExecutableFinder(),
        soundfont=os.environ.get("EI_SOUNDFONT") or None,
        environ=os.environ,
    )
    try:
        real.locate()
    except ApplicationError as missing:
        pytest.skip(missing.message)
    return real


def peak(wav: bytes) -> int:
    with wave.open(io.BytesIO(wav)) as sound:
        samples = array("h", sound.readframes(sound.getnframes()))
    return max(abs(s) for s in samples)


def arranged() -> tuple[Score, bytes]:
    score = golden()
    profile = TomlGenreProfileLibrary(GenreProfileParser()).get("pop")
    arrangement = Arranger(DrumGrooves()).arrange(score, profile, 7)
    return score, MidiWriter().write_band(score, arrangement)


def test_the_whole_band_renders_to_a_wav_with_sound_and_about_the_songs_length() -> None:
    score, midi = arranged()
    result = renderer().render(midi)
    assert result.status == 0, result.log
    assert score.seconds - 0.05 <= result.seconds <= score.seconds + TAIL, (
        f"the score runs {score.seconds:.3f}s, the render {result.seconds:.3f}s"
    )
    assert 500 < peak(result.wav) <= 32767


@pytest.mark.parametrize("part", ["drums", "bass", "piano"])
def test_each_part_renders_alone_with_sound(part: str) -> None:
    score = golden()
    profile = TomlGenreProfileLibrary(GenreProfileParser()).get("pop")
    arrangement = Arranger(DrumGrooves()).arrange(score, profile, 7)
    result = renderer().render(MidiWriter().write_band(score, arrangement, (part,)))
    assert result.status == 0, result.log
    assert peak(result.wav) > 500


def test_the_same_midi_renders_to_the_same_length() -> None:
    _, midi = arranged()
    real = renderer()
    assert real.render(midi).seconds == real.render(midi).seconds


def test_a_file_that_is_not_midi_is_a_failure_with_a_log() -> None:
    result = renderer().render(b"this is not a MIDI file")
    assert result.status != 0 and result.wav == b""
