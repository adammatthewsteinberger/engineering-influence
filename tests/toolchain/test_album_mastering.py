"""Mixing and mastering with the real ffmpeg: stems become a mix of the score's length, and the master lands on -14 LUFS.

Run with ``uv run pytest -m toolchain``; a machine without ffmpeg skips it. The signal is seeded noise and a sine, written
with the standard library, so no audio file ships with the test.
"""

import io
import math
import os
import random
import shutil
import struct
import wave

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.mastering.ffmpeg_ebur128_meter import FfmpegEbur128Meter
from engineering_influence.infrastructure.mastering.ffmpeg_mix_master import FfmpegMixMaster
from engineering_influence.infrastructure.mastering.wave_audio_inspector import WaveAudioInspector
from engineering_influence.infrastructure.process.process_runner import ProcessRunner
from engineering_influence.infrastructure.tools.path_executable_finder import PathExecutableFinder
from engineering_influence.models.music.mix_stem import MixStem

pytestmark = [
    pytest.mark.toolchain,
    pytest.mark.skipif(
        shutil.which(os.environ.get("EI_FFMPEG") or "ffmpeg") is None,
        reason="ffmpeg is not installed",
    ),
]

RATE = 44_100
SECONDS = 10.7  # the length of the golden score, which FluidSynth's stems outlast


def stem(seconds: float, kind: str, channels: int, rate: int = RATE) -> bytes:
    """A 16-bit WAV of seeded noise or a 220 Hz sine, quiet enough to leave room in the mix."""
    noise = random.Random(7)
    frames = bytearray()
    for n in range(int(seconds * rate)):
        value = (
            noise.gauss(0, 0.05)
            if kind == "noise"
            else 0.1 * math.sin(2 * math.pi * 220 * n / rate)
        )
        frames += struct.pack("<h", int(value * 32767)) * channels
    out = io.BytesIO()
    with wave.open(out, "wb") as sound:
        sound.setnchannels(channels)
        sound.setsampwidth(2)
        sound.setframerate(rate)
        sound.writeframes(bytes(frames))
    return out.getvalue()


def heard_level(audio: bytes) -> float:
    """The loudest sample of an encoded file in dB, read by decoding it with ffmpeg's volumedetect."""
    import subprocess
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as scratch:
        source = Path(scratch) / "in.mp3"
        source.write_bytes(audio)
        done = subprocess.run(
            [os.environ.get("EI_FFMPEG") or "ffmpeg", "-nostdin", "-i", str(source),
             "-af", "volumedetect", "-f", "null", "-"],
            capture_output=True, text=True, check=True, timeout=60,
        )  # fmt: skip
    line = next(item for item in done.stderr.splitlines() if "max_volume" in item)
    return float(line.split("max_volume:")[1].split("dB")[0])


def tools() -> tuple[FfmpegMixMaster, FfmpegEbur128Meter, WaveAudioInspector]:
    command = os.environ.get("EI_FFMPEG") or "ffmpeg"
    inspector = WaveAudioInspector()
    mixer = FfmpegMixMaster(
        ProcessRunner(), PathExecutableFinder(), inspector, command=command, environ=os.environ
    )
    meter = FfmpegEbur128Meter(
        ProcessRunner(), PathExecutableFinder(), command=command, environ=os.environ
    )
    try:
        mixer.locate()
    except ApplicationError as missing:
        pytest.skip(missing.message)
    return mixer, meter, inspector


def test_stems_that_outlast_the_song_are_cut_to_its_length_and_the_master_lands_on_the_target() -> (
    None
):
    mixer, meter, inspector = tools()
    band = stem(SECONDS + 7.2, "noise", 2)  # a tail like FluidSynth's
    voice = stem(
        SECONDS - 1.0, "sine", 1, rate=22_050
    )  # shorter than the song, and another rate, and mono
    mixed = mixer.mix([MixStem("vocal", voice, 0.0), MixStem("drums", band, -6.0)], SECONDS)
    assert mixed.status == 0, mixed.log
    facts = inspector.inspect(mixed.wav)
    assert facts.seconds == pytest.approx(SECONDS, abs=0.05) and (
        facts.sample_rate,
        facts.channels,
    ) == (RATE, 2)

    heard = meter.measure(mixed.wav)
    mastered = mixer.master(mixed.wav, -14.0 - heard.integrated, -1.0)
    assert mastered.status == 0, mastered.log
    result = meter.measure(mastered.wav)
    assert result.integrated == pytest.approx(-14.0, abs=0.5)
    assert result.true_peak <= -1.0
    final = inspector.inspect(mastered.wav)
    assert (final.sample_rate, final.channels, final.clipped_samples, final.non_finite_samples) == (
        RATE,
        2,
        0,
        0,
    )
    assert final.seconds == pytest.approx(SECONDS, abs=0.05)
    with wave.open(io.BytesIO(mastered.wav)) as sound:
        assert sound.getsampwidth() == 3  # 24-bit


def test_a_mix_that_is_hotter_than_full_scale_is_limited_not_clipped() -> None:
    mixer, meter, inspector = tools()
    loud = stem(5.0, "noise", 2)
    mastered = mixer.master(loud, 24.0, -1.0)  # far more gain than the signal can take
    assert mastered.status == 0, mastered.log
    assert inspector.inspect(mastered.wav).clipped_samples == 0
    assert meter.measure(mastered.wav).true_peak <= -1.0


def test_digital_silence_has_no_loudness_and_says_so() -> None:
    _, meter, _ = tools()
    silent = io.BytesIO()
    with wave.open(silent, "wb") as sound:
        sound.setnchannels(2)
        sound.setsampwidth(2)
        sound.setframerate(RATE)
        sound.writeframes(bytes(4 * RATE))
    with pytest.raises(ApplicationError, match="silent"):
        meter.measure(silent.getvalue())


def test_a_stem_with_a_latin_one_tag_leaves_no_tag_in_the_mix_and_the_meter_still_reads_it() -> (
    None
):
    mixer, meter, _ = tools()
    plain = stem(3.0, "sine", 2)
    tag = b"INFOICMT" + struct.pack("<I", 9) + "café take".encode("latin-1") + b"\x00"
    listing = b"LIST" + struct.pack("<I", 4 + len(tag) + 1) + b"INFO"[:4] + tag[:-1] + b"\x00\x00"
    tagged = b"RIFF" + struct.pack("<I", len(plain) - 8 + len(listing)) + plain[8:] + listing
    mixed = mixer.mix([MixStem("vocal", tagged, 0.0)], 3.0)
    assert mixed.status == 0, mixed.log
    assert b"caf" not in mixed.wav
    assert meter.measure(mixed.wav).integrated < 0


def test_stems_that_are_all_shorter_than_the_song_still_give_a_mix_of_its_length() -> None:
    mixer, _, inspector = tools()
    mixed = mixer.mix([MixStem("drums", stem(8.0, "noise", 2), 0.0)], 10.0)
    assert mixed.status == 0, mixed.log
    assert inspector.inspect(mixed.wav).seconds == pytest.approx(10.0, abs=0.05)


def test_a_recording_too_quiet_to_measure_is_refused_not_given_a_made_up_loudness() -> None:
    mixer, meter, _ = tools()
    faint = mixer.mix(
        [MixStem("drums", stem(5.0, "noise", 2), -60.0)], 5.0
    )  # noise at about -86 dBFS
    assert faint.status == 0, faint.log
    with pytest.raises(ApplicationError, match="silent"):
        meter.measure(faint.wav)


def test_a_master_is_encoded_as_flac_a_dithered_sixteen_bit_wav_and_a_thirty_second_preview() -> (
    None
):
    from engineering_influence.infrastructure.mastering.ffmpeg_release_encoder import (
        FfmpegReleaseEncoder,
    )

    mixer, _, inspector = tools()
    master = mixer.master(stem(65.0, "noise", 2), 6.0, -1.0)
    assert master.status == 0, master.log
    release = FfmpegReleaseEncoder(
        ProcessRunner(),
        PathExecutableFinder(),
        command=os.environ.get("EI_FFMPEG") or "ffmpeg",
        environ=os.environ,
    )
    flac = release.flac(master.wav, {"title": "Café", "track": "1/1"})
    assert flac[:4] == b"fLaC" and b"Caf" in flac
    sixteen = release.wav16(master.wav)
    with wave.open(io.BytesIO(sixteen)) as sound:
        assert (sound.getsampwidth(), sound.getframerate(), sound.getnchannels()) == (2, RATE, 2)
        assert sound.getnframes() / RATE == pytest.approx(65.0, abs=0.05)
    preview = release.preview(master.wav, {"title": "Café"})
    assert preview[:3] == b"ID3" or preview[:2] == b"\xff\xfb"
    assert (
        30 * 192_000 / 8 * 0.9 < len(preview) < 30 * 192_000 / 8 * 1.1
    )  # thirty seconds at 192 kbps
    assert (
        heard_level(preview) > -40.0
    )  # a constant bit rate is the same size for silence, so listen
    assert inspector.inspect(master.wav).seconds == pytest.approx(65.0, abs=0.05)
