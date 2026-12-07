"""RenderedAudio: a finished render has sound and a length; a failed one carries only its status and log."""

import pytest

from engineering_influence.models.music.rendered_audio import RenderedAudio


def test_a_finished_render_holds_its_wav_length_and_log() -> None:
    done = RenderedAudio(0, b"RIFF", 2.5, "ok")
    assert (done.status, done.wav, done.seconds, done.log) == (0, b"RIFF", 2.5, "ok")


@pytest.mark.parametrize(("wav", "seconds"), [(b"", 2.5), (b"RIFF", 0.0), (b"RIFF", -1.0)])
def test_a_finished_render_without_sound_or_length_is_refused(wav: bytes, seconds: float) -> None:
    with pytest.raises(ValueError, match="a finished render has sound and a length"):
        RenderedAudio(0, wav, seconds, "ok")


def test_a_failed_render_carries_only_its_status_and_log() -> None:
    failed = RenderedAudio(1, b"", 0.0, "fluidsynth: no soundfont")
    assert (failed.status, failed.wav, failed.log) == (1, b"", "fluidsynth: no soundfont")
