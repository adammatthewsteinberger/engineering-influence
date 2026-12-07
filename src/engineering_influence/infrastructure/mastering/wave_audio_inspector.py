# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Reads every sample of a WAV file for clipping, silence and bad samples, with the standard library alone."""

import struct
import sys
from array import array
from math import isfinite
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.audio_inspector_interface import AudioInspectorInterface
from engineering_influence.models.music.audio_facts import AudioFacts


class WaveAudioInspector(AudioInspectorInterface):
    """Reads 16-, 24- and 32-bit integer and 32- and 64-bit floating-point WAV files (``wave`` reads neither the 24-bit nor
    the floating-point ones the mix is made of), including the ``WAVE_FORMAT_EXTENSIBLE`` header ffmpeg writes for more
    than two channels. The samples are read in blocks of a tenth of a second, so a song is a few seconds of work. The file's samples are held in memory (about the size of the file, four
    times that for 24-bit).

    A block quieter than -60 dBFS is silent, and a sample at or within 0.01% of full scale is clipped. The file is
    refused, with ``STAGE_OUTPUT_INVALID``, when it is not a RIFF WAV, has no sound, or is a format this does not read.
    """

    BLOCK_SECONDS: ClassVar[float] = 0.1
    SILENCE: ClassVar[float] = 0.001
    CLIP: ClassVar[float] = 0.9999
    PCM: ClassVar[int] = 1
    FLOAT: ClassVar[int] = 3
    EXTENSIBLE: ClassVar[int] = 0xFFFE
    CODES: ClassVar[dict[tuple[int, int], str]] = {
        (1, 16): "h",
        (1, 32): "i",
        (3, 32): "f",
        (3, 64): "d",
    }

    def inspect(self, wav: bytes) -> AudioFacts:
        """What the file holds, or STAGE_OUTPUT_INVALID when it is not a WAV this can read."""
        tag, channels, rate, bits, data = self._parse(wav)
        samples = self._samples(
            tag, bits, data[: len(data) // (bits // 8 * channels) * (bits // 8 * channels)]
        )
        frames = len(samples) // channels
        if frames == 0:
            raise self._invalid("the file holds no sound")
        scale = {16: 32768.0, 24: 2.0**31, 32: 2.0**31 if tag == self.PCM else 1.0, 64: 1.0}[bits]
        silence, clip = self.SILENCE * scale, self.CLIP * scale
        floating = tag == self.FLOAT
        per_block = max(1, int(rate * self.BLOCK_SECONDS))
        peak, clipped, bad, quiet, longest = 0.0, 0, 0, 0, 0
        for start in range(0, len(samples), per_block * channels):
            block = samples[start : start + per_block * channels]
            span = len(block) // channels
            if floating and not isfinite(sum(block)):
                bad += sum(1 for x in block if not isfinite(x))
                block = array(block.typecode, (x for x in block if isfinite(x)))
            loudest = max(max(block), -min(block)) if block else 0.0
            peak = max(peak, loudest)
            if loudest >= clip:
                clipped += sum(1 for x in block if abs(x) >= clip)
            quiet = quiet + span if loudest < silence else 0
            longest = max(longest, quiet)
        return AudioFacts(frames / rate, rate, channels, peak / scale, clipped, longest / rate, bad)

    def _parse(self, wav: bytes) -> tuple[int, int, int, int, bytes]:
        if len(wav) < 12 or wav[:4] != b"RIFF" or wav[8:12] != b"WAVE":
            raise self._invalid("the file is not a RIFF WAV")
        fmt: tuple[int, int, int, int] | None = None
        at = 12
        while at + 8 <= len(wav):
            name, size = wav[at : at + 4], struct.unpack_from("<I", wav, at + 4)[0]
            body = at + 8
            if name == b"fmt " and size >= 16 and body + 16 <= len(wav):
                tag, channels, rate, _, _, bits = struct.unpack_from("<HHIIHH", wav, body)
                if tag == self.EXTENSIBLE and size >= 26 and body + 26 <= len(wav):
                    tag = struct.unpack_from("<H", wav, body + 24)[0]
                fmt = (tag, channels, rate, bits)
            elif name == b"data":
                if fmt is None:
                    raise self._invalid("the data comes before the format")
                return (*self._checked(fmt), wav[body : body + min(size, len(wav) - body)])
            at = body + size + (size & 1)
        raise self._invalid("the file has no format or no data")

    def _checked(self, fmt: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
        tag, channels, rate, bits = fmt
        if channels < 1 or rate < 1:
            raise self._invalid("the file has no channels or no sample rate")
        if (tag, bits) not in self.CODES and (tag, bits) != (self.PCM, 24):
            raise self._invalid(
                f"format {tag} at {bits} bits is not one this reads (PCM 16, 24 and 32, float 32 and 64)"
            )
        return tag, channels, rate, bits

    def _samples(self, tag: int, bits: int, data: bytes) -> array[float]:
        if (tag, bits) == (self.PCM, 24):
            wide = bytearray(len(data) // 3 * 4)
            wide[1::4], wide[2::4], wide[3::4] = data[0::3], data[1::3], data[2::3]
            data = bytes(wide)
            code = "i"
        else:
            code = self.CODES[(tag, bits)]
        samples: array[float] = array(code)
        samples.frombytes(data)
        if (
            sys.byteorder == "big"
        ):  # pragma: no cover - WAV is little-endian and CI is not big-endian
            samples.byteswap()
        return samples

    @staticmethod
    def _invalid(why: str) -> ApplicationError:
        return ApplicationError(
            code="STAGE_OUTPUT_INVALID", message=f"cannot inspect the audio: {why}", http_status=422
        )
