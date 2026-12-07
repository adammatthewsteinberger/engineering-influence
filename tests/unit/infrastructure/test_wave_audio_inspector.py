"""WaveAudioInspector: clipping, silence, bad samples and length, read from WAV files of every format a mix can be."""

import struct
from array import array
from math import nan

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.mastering.wave_audio_inspector import WaveAudioInspector

RATE = 1000  # a tenth of a second is 100 frames


def riff(
    tag: int,
    bits: int,
    data: bytes,
    channels: int = 1,
    rate: int = RATE,
    extensible: bool = False,
    before: bytes = b"",
    size: int | None = None,
) -> bytes:
    align = channels * bits // 8
    fmt = struct.pack(
        "<HHIIHH", 0xFFFE if extensible else tag, channels, rate, rate * align, align, bits
    )
    if extensible:
        fmt += (
            struct.pack("<HHIH", 22, bits, 0, tag)
            + b"\x00\x00\x00\x00\x10\x00\x80\x00\x00\xaa\x00\x38\x9b\x71"
        )
    declared = len(data) if size is None else size
    body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt + before
    body += b"data" + struct.pack("<I", declared) + data + (b"\x00" if len(data) % 2 else b"")
    return b"RIFF" + struct.pack("<I", len(body)) + body


def pcm16(values: list[int]) -> bytes:
    return array("h", values).tobytes()


def inspect(wav: bytes):  # type: ignore[no-untyped-def]
    return WaveAudioInspector().inspect(wav)


def test_the_length_rate_channels_and_peak_of_a_sixteen_bit_file_are_read() -> None:
    facts = inspect(riff(1, 16, pcm16([0, 16384, -8192, 0] * 500), channels=2))
    assert (facts.seconds, facts.sample_rate, facts.channels) == (1.0, RATE, 2)
    assert facts.peak == pytest.approx(0.5)
    assert (facts.clipped_samples, facts.non_finite_samples) == (0, 0)


def test_a_twenty_four_bit_file_is_read_as_the_mastered_files_are() -> None:
    samples = [0, 4_194_304, -8_388_608, 1000] * 100  # 0.5, -1.0 of 24-bit full scale
    data = b"".join(struct.pack("<i", v)[:3] for v in samples)
    facts = inspect(riff(1, 24, data))
    assert facts.peak == pytest.approx(1.0) and facts.clipped_samples == 100
    assert facts.seconds == pytest.approx(0.4)


def test_a_thirty_two_bit_integer_file_is_read() -> None:
    data = array("i", [0, 2**30] * 100).tobytes()
    assert inspect(riff(1, 32, data)).peak == pytest.approx(0.5)


def test_floating_point_files_may_pass_full_scale_and_are_read_in_both_widths() -> None:
    for code, bits in (("f", 32), ("d", 64)):
        facts = inspect(riff(3, bits, array(code, [0.0, 1.5, -0.25] * 100).tobytes()))
        assert facts.peak == pytest.approx(1.5) and facts.clipped_samples == 100


def test_the_extensible_header_ffmpeg_writes_is_understood() -> None:
    facts = inspect(riff(3, 32, array("f", [0.25] * 200).tobytes(), channels=2, extensible=True))
    assert facts.channels == 2 and facts.peak == pytest.approx(0.25)


def test_nan_and_infinite_samples_are_counted_and_do_not_hide_the_peak() -> None:
    values = [0.5] * 100 + [nan, float("inf"), -float("inf"), 0.25] + [0.1] * 96
    facts = inspect(riff(3, 32, array("f", values).tobytes()))
    assert facts.non_finite_samples == 3 and facts.peak == pytest.approx(0.5)


def test_a_block_of_nothing_but_bad_samples_has_no_peak_and_does_not_crash() -> None:
    facts = inspect(riff(3, 32, array("f", [nan] * 100 + [0.5] * 100).tobytes()))
    assert facts.non_finite_samples == 100 and facts.peak == pytest.approx(0.5)


def test_clipping_is_a_sample_at_full_scale_and_a_loud_one_is_not() -> None:
    assert inspect(riff(1, 16, pcm16([32767, -32768, 30000] * 100))).clipped_samples == 200
    assert inspect(riff(1, 16, pcm16([30000, -30000] * 100))).clipped_samples == 0


def test_the_longest_run_of_quiet_blocks_is_the_silence() -> None:
    loud, quiet = [8000] * 100, [10] * 100  # -60 dBFS is 33 of 32768; 10 is under it
    facts = inspect(riff(1, 16, pcm16(loud * 2 + quiet * 3 + loud + quiet + loud)))
    assert facts.longest_silence_seconds == pytest.approx(0.3)


def test_silence_at_the_end_and_a_partial_last_block_count() -> None:
    facts = inspect(riff(1, 16, pcm16([8000] * 100 + [0] * 150)))
    assert facts.longest_silence_seconds == pytest.approx(0.15) and facts.seconds == pytest.approx(
        0.25
    )
    assert inspect(riff(1, 16, pcm16([0] * 300))).peak == 0.0


def test_a_chunk_before_the_data_and_a_data_size_past_the_end_are_tolerated() -> None:
    data = pcm16([100] * 200)
    assert (
        inspect(riff(1, 16, data, before=b"LIST" + struct.pack("<I", 3) + b"abc\x00")).seconds
        == 0.2
    )
    assert inspect(riff(1, 16, data, size=0xFFFFFFFF)).seconds == 0.2


def test_a_half_frame_at_the_end_is_dropped() -> None:
    assert inspect(riff(1, 16, pcm16([100] * 200) + b"\x01", channels=2)).seconds == pytest.approx(
        0.1
    )


@pytest.mark.parametrize(
    ("wav", "why"),
    [
        (b"", "RIFF"),
        (b"RIFX" + b"\x00" * 20, "RIFF"),
        (b"RIFF\x04\x00\x00\x00WAVE", "no format"),
        (riff(1, 16, b""), "no sound"),
        (riff(1, 16, b"\x01"), "no sound"),
        (riff(2, 16, pcm16([1] * 100)), "not one this reads"),
        (riff(1, 8, b"\x80" * 100), "not one this reads"),
        (riff(1, 16, pcm16([1] * 100), channels=0), "no channels"),
        (riff(1, 16, pcm16([1] * 100), rate=0), "no channels or no sample rate"),
    ],
)
def test_a_file_that_is_not_a_readable_wav_is_refused(wav: bytes, why: str) -> None:
    with pytest.raises(ApplicationError) as error:
        inspect(wav)
    assert error.value.code == "STAGE_OUTPUT_INVALID" and why in error.value.message


def test_data_before_the_format_is_refused() -> None:
    wav = b"RIFF" + struct.pack("<I", 12) + b"WAVE" + b"data" + struct.pack("<I", 0) + b"fmt "
    with pytest.raises(ApplicationError, match="comes before"):
        inspect(wav)
