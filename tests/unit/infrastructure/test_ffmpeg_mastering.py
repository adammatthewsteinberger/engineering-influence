"""FfmpegMixMaster and FfmpegEbur128Meter: the ffmpeg commands they build, and what they make of ffmpeg's answers."""

from collections.abc import Mapping
from pathlib import Path

import pytest

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.errors.typesetting.book_build_error import BookBuildError
from engineering_influence.infrastructure.mastering.ffmpeg_ebur128_meter import FfmpegEbur128Meter
from engineering_influence.infrastructure.mastering.ffmpeg_mix_master import FfmpegMixMaster
from engineering_influence.infrastructure.process.interfaces.process_runner_interface import (
    ProcessRunnerInterface,
)
from engineering_influence.interfaces.audio_inspector_interface import AudioInspectorInterface
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.models.music.audio_facts import AudioFacts
from engineering_influence.models.music.mix_stem import MixStem
from engineering_influence.models.tool_limits import ToolLimits

LOG = """[Parsed_ebur128_0 @ 0x1] t: 0.1   TARGET:-23 LUFS    M: -120.7 S: -120.7     I: -70.0 LUFS       LRA:   0.0 LU  FTPK: -inf dBFS  TPK: -inf dBFS
[Parsed_ebur128_0 @ 0x1] t: 5.7   TARGET:-23 LUFS    M: -13.8 S: -11.2     I: -14.1 LUFS       LRA:   0.0 LU  FTPK: -3.1 dBFS  TPK: -3.1 dBFS
[Parsed_ebur128_0 @ 0x1] t: 5.8   TARGET:-23 LUFS    M: -13.8 S:-14.5     I: -14.1 LUFS       LRA:   0.0 LU  FTPK: -3.1 dBFS  TPK: -3.1 dBFS
[Parsed_ebur128_0 @ 0x1] Summary:

  Integrated loudness:
    I:         -14.1 LUFS
    Threshold: -24.1 LUFS

  Loudness range:
    LRA:         0.0 LU

  True peak:
    Peak:       -3.1 dBFS
"""


class Finder(ExecutableFinderInterface):
    def __init__(self, found: str | None = "/usr/bin/ffmpeg") -> None:
        self.found = found
        self.asked: list[str] = []

    def find(self, name: str) -> str | None:
        self.asked.append(name)
        return self.found


class Runner(ProcessRunnerInterface):
    """Pretends to be ffmpeg: it writes ``out.wav`` in its folder, unless told to fail, and answers with ``stderr``."""

    def __init__(
        self,
        status: int = 0,
        wrote: bytes | None = b"WAVDATA",
        stderr: str = "",
        raises: Exception | None = None,
    ) -> None:
        self.status = status
        self.wrote = wrote
        self.stderr = stderr
        self.raises = raises
        self.calls: list[list[str]] = []
        self.inputs: dict[str, bytes] = {}
        self.environments: list[Mapping[str, str] | None] = []
        self.folders: list[Path] = []

    def run(
        self,
        command: list[str],
        limits: ToolLimits,
        cwd: Path | None = None,
        env: Mapping[str, str] | None = None,
        watch: Path | None = None,
    ) -> tuple[int, str, str]:
        assert cwd is not None and watch == cwd
        self.calls.append(command)
        self.environments.append(env)
        self.folders.append(cwd)
        self.inputs = {p.name: p.read_bytes() for p in cwd.glob("*.wav")}
        if self.raises is not None:
            raise self.raises
        if self.wrote is not None and self.status == 0:
            (cwd / "out.wav").write_bytes(self.wrote)
        return self.status, "", self.stderr


class Inspector(AudioInspectorInterface):
    def __init__(self, seconds: float = 10.0, broken: bool = False) -> None:
        self.seconds = seconds
        self.broken = broken
        self.seen: list[bytes] = []

    def inspect(self, wav: bytes) -> AudioFacts:
        self.seen.append(wav)
        if self.broken:
            raise ApplicationError(
                code="STAGE_OUTPUT_INVALID", message="not a WAV", http_status=422
            )
        return AudioFacts(self.seconds, 44100, 2, 0.5, 0, 0.0, 0)


def mixer(
    runner: Runner, finder: Finder | None = None, inspector: Inspector | None = None
) -> FfmpegMixMaster:
    return FfmpegMixMaster(
        runner,
        finder or Finder(),
        inspector or Inspector(),
        environ={"PATH": "/bin", "SECRET": "x"},
    )


STEMS = [MixStem("vocal", b"v", 0.0), MixStem("drums", b"d", -6.0)]


def test_a_mix_gives_every_stem_its_own_input_gain_and_cut_and_sums_them_without_normalising() -> (
    None
):
    runner = Runner()
    result = mixer(runner).mix(STEMS, 10.0)
    assert (result.status, result.wav, result.seconds) == (0, b"WAVDATA", 10.0)
    command = runner.calls[0]
    assert command[0] == "/usr/bin/ffmpeg" and command[command.index("-i") + 1] == "s0.wav"
    assert command.count("-i") == 2 and "-nostdin" in command and command[-1] == "out.wav"
    graph = command[command.index("-filter_complex") + 1]
    assert (
        "[0:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=0.000dB,apad=whole_dur=10.000000,atrim=end=10.000000"
        in graph
    )
    assert "[1:a]" in graph and "volume=-6.000dB" in graph
    assert (
        "[a0][a1]amix=inputs=2:normalize=0:duration=longest,afade=t=out:st=9.750000:d=0.250000,atrim=end=10.000000[mix]"
        in graph
    )
    assert command[command.index("-c:a") + 1] == "pcm_f32le"
    assert runner.inputs == {"s0.wav": b"v", "s1.wav": b"d"}


def test_the_scratch_folder_is_gone_and_the_tool_gets_only_an_allow_listed_environment() -> None:
    runner = Runner()
    mixer(runner).mix(STEMS, 10.0)
    assert not runner.folders[0].exists()
    assert runner.environments[0] is not None and "SECRET" not in runner.environments[0]


def test_a_very_short_song_fades_over_half_its_length() -> None:
    runner = Runner()
    mixer(runner).mix(STEMS[:1], 0.4)
    assert (
        "afade=t=out:st=0.200000:d=0.200000"
        in runner.calls[0][runner.calls[0].index("-filter_complex") + 1]
    )


@pytest.mark.parametrize(("stems", "seconds"), [([], 10.0), (STEMS, 0.0), (STEMS, float("nan"))])
def test_a_mix_with_nothing_to_mix_or_no_length_is_a_mistake(
    stems: list[MixStem], seconds: float
) -> None:
    with pytest.raises(ValueError, match="stems and a length"):
        mixer(Runner()).mix(stems, seconds)


def test_a_master_raises_the_level_and_limits_under_the_ceiling_with_headroom_for_true_peaks() -> (
    None
):
    runner = Runner()
    result = mixer(runner).master(b"mix", 6.5, -1.0)
    assert (result.status, result.seconds) == (0, 10.0)
    command = runner.calls[0]
    chain = command[command.index("-af") + 1]
    # the ceiling is -2.5 dBFS, limited at four times the rate and brought back down
    assert chain == (
        "volume=6.5000dB,aresample=176400,"
        "alimiter=limit=0.749894:attack=5:release=50:level=0,aresample=44100"
    )
    assert (
        command[command.index("-c:a") + 1] == "pcm_s24le"
        and command[command.index("-ar") + 1] == "44100"
    )
    assert command[command.index("-ac") + 1] == "2" and runner.inputs == {"s0.wav": b"mix"}


@pytest.mark.parametrize(("ceiling", "limit"), [(-24.0, "0.0625"), (6.0, "1.000000")])
def test_the_limiter_ceiling_stays_inside_what_the_limiter_accepts(
    ceiling: float, limit: str
) -> None:
    runner = Runner()
    mixer(runner).master(b"mix", 0.0, ceiling)
    assert f"limit={limit}" in runner.calls[0][runner.calls[0].index("-af") + 1]


def test_a_failed_run_is_returned_with_its_status_and_the_logs_tail() -> None:
    log = "\n".join(f"line {n}" for n in range(100))
    result = mixer(Runner(status=1, stderr=log)).mix(STEMS, 10.0)
    assert result.status == 1 and result.wav == b"" and result.log.endswith("line 99")
    assert "line 50" not in result.log


def test_a_run_that_leaves_no_file_is_a_failure_even_at_status_zero() -> None:
    result = mixer(Runner(wrote=None)).master(b"mix", 0.0, -1.0)
    assert result.status == 1 and result.wav == b""


def test_a_file_the_inspector_cannot_read_is_a_failure_that_says_why() -> None:
    result = mixer(Runner(), inspector=Inspector(broken=True)).mix(STEMS, 10.0)
    assert result.status == 1 and "not a WAV" in result.log


@pytest.mark.parametrize("error", [BookBuildError("too slow"), OSError("no disk")])
def test_a_tool_that_passes_its_limits_or_cannot_start_is_a_failed_render_not_a_crash(
    error: Exception,
) -> None:
    result = mixer(Runner(raises=error)).mix(STEMS, 10.0)
    assert result.status == 1 and str(error) in result.log


def test_a_missing_ffmpeg_is_raised_before_anything_runs() -> None:
    runner = Runner()
    with pytest.raises(ApplicationError) as error:
        mixer(runner, Finder(None)).mix(STEMS, 10.0)
    assert error.value.code == "MASTERING_NOT_CONFIGURED" and "EI_FFMPEG" in error.value.message
    assert runner.calls == []
    with pytest.raises(ApplicationError):
        mixer(runner, Finder(None)).locate()
    assert mixer(runner).locate() == "/usr/bin/ffmpeg"


def test_the_command_name_is_looked_up_as_given() -> None:
    finder = Finder()
    FfmpegMixMaster(Runner(), finder, Inspector(), command="/opt/ffmpeg").locate()
    assert finder.asked == ["/opt/ffmpeg"]


def meter(runner: Runner, finder: Finder | None = None) -> FfmpegEbur128Meter:
    return FfmpegEbur128Meter(runner, finder or Finder(), environ={"PATH": "/bin"})


def test_the_summary_gives_the_integrated_loudness_and_peak_and_the_frames_the_short_term_maximum() -> (
    None
):
    runner = Runner(stderr=LOG)
    reading = meter(runner).measure(b"wav")
    assert (reading.integrated, reading.true_peak, reading.short_term_max) == (-14.1, -3.1, -11.2)
    command = runner.calls[0]
    assert command[command.index("-af") + 1] == "ebur128=peak=true" and "-nostats" in command
    assert runner.inputs == {"in.wav": b"wav"} and not runner.folders[0].exists()


@pytest.mark.parametrize(
    ("log", "why"),
    [
        ("nothing useful", "no summary"),
        (LOG.replace("Summary:", "Done:"), "no summary"),
        (LOG.replace("I:         -14.1", "I:         "), "no summary"),
        (LOG.replace("Peak:       -3.1 dBFS", ""), "no summary"),
        (
            LOG.replace("-inf dBFS", "-inf dBFS").replace("Peak:       -3.1", "Peak:       -inf"),
            "silent",
        ),
        (
            LOG.replace(
                "I:         -14.1 LUFS\n    Threshold", "I:         -inf LUFS\n    Threshold"
            ),
            "silent",
        ),
        (
            LOG.replace(" S: -11.2", " S: nan")
            .replace(" S: -120.7", " S: -nan")
            .replace("S:-14.5", "S: -inf"),
            "no short-term",
        ),
    ],
)
def test_a_log_that_does_not_read_like_a_meter_is_a_failed_measurement_never_a_made_up_one(
    log: str, why: str
) -> None:
    with pytest.raises(ApplicationError) as error:
        meter(Runner(stderr=log)).measure(b"wav")
    assert error.value.code == "STAGE_OUTPUT_INVALID" and why in error.value.message


def test_a_failed_run_quotes_the_logs_tail_and_status() -> None:
    with pytest.raises(ApplicationError) as error:
        meter(Runner(status=69, stderr="Invalid data found when processing input")).measure(b"wav")
    assert "status 69" in error.value.message and "Invalid data" in error.value.message


@pytest.mark.parametrize("raised", [BookBuildError("too slow"), OSError("gone")])
def test_a_meter_that_passes_its_limits_or_cannot_start_is_a_failed_measurement(
    raised: Exception,
) -> None:
    with pytest.raises(ApplicationError) as error:
        meter(Runner(raises=raised)).measure(b"wav")
    assert str(raised) in error.value.message


def test_no_ffmpeg_for_the_meter_is_a_mistake_in_the_setup() -> None:
    with pytest.raises(ApplicationError) as error:
        meter(Runner(), Finder(None)).measure(b"wav")
    assert error.value.code == "MASTERING_NOT_CONFIGURED"


def test_every_input_is_read_as_a_wav_and_no_tag_of_a_stem_reaches_the_output() -> None:
    runner = Runner()
    mixer(runner).mix(STEMS, 10.0)
    mixer(runner).master(b"mix", 0.0, -1.0)
    for command in runner.calls:
        for at, word in enumerate(command):
            if word == "-i":
                assert command[at - 2 : at] == ["-f", "wav"]
        assert "-map_metadata" in command and command[command.index("-map_metadata") + 1] == "-1"
        assert command[command.index("-fflags") + 1] == "+bitexact" and command[-1] == "out.wav"


def test_a_stem_shorter_than_the_song_is_padded_so_the_mix_is_never_short() -> None:
    runner = Runner()
    mixer(runner).mix(STEMS[:1], 10.0)
    graph = runner.calls[0][runner.calls[0].index("-filter_complex") + 1]
    assert "apad=whole_dur=10.000000,atrim=end=10.000000" in graph


def test_a_recording_at_the_meters_floor_has_no_loudness_whatever_its_peak() -> None:
    quiet = LOG.replace(
        "I:         -14.1 LUFS\n    Threshold", "I:         -70.0 LUFS\n    Threshold"
    )
    with pytest.raises(ApplicationError, match="silent"):
        meter(Runner(stderr=quiet)).measure(b"wav")


def test_output_that_is_not_text_is_a_failed_measurement_not_a_crash() -> None:
    with pytest.raises(ApplicationError) as error:
        meter(
            Runner(raises=UnicodeDecodeError("utf-8", b"\xe9", 0, 1, "invalid continuation byte"))
        ).measure(b"wav")
    assert error.value.code == "STAGE_OUTPUT_INVALID"
