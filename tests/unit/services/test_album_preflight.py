"""The album pre-flight: what can be known before any money is spent, checked when the run is created."""

from collections.abc import Sequence

import pytest
from album_fixtures import GENRES

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.accompaniment_renderer_interface import (
    AccompanimentRendererInterface,
)
from engineering_influence.interfaces.engraver_interface import EngraverInterface
from engineering_influence.interfaces.mix_master_interface import MixMasterInterface
from engineering_influence.interfaces.singer_interface import SingerInterface
from engineering_influence.interfaces.voice_bank_interface import VoiceBankInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.attestation import Attestation
from engineering_influence.models.music.casting_need import CastingNeed
from engineering_influence.models.music.mix_stem import MixStem
from engineering_influence.models.music.rendered_audio import RenderedAudio
from engineering_influence.models.music.sheet_engraving import SheetEngraving
from engineering_influence.models.music.voice import Voice
from engineering_influence.models.music.voice_request import VoiceRequest
from engineering_influence.models.music.voicebank import Voicebank
from engineering_influence.services.album_preflight import AlbumPreflight
from engineering_influence.services.interfaces.voice_caster_interface import VoiceCasterInterface


class Bank(VoiceBankInterface):
    def banks(self) -> tuple[Voicebank, ...]:
        return ()

    def attestations(self) -> tuple[Attestation, ...]:
        return ()

    def attest(self, attestation: Attestation) -> None:
        raise AssertionError("pre-flight never writes")


class Caster(VoiceCasterInterface):
    """Records the need it is asked about, and refuses when told to."""

    def __init__(self, refuse: bool = False) -> None:
        self.refuse = refuse
        self.needs: list[CastingNeed] = []
        self.requests: list[Sequence[VoiceRequest]] = []

    def cast(
        self,
        banks: Sequence[Voicebank],
        attestations: Sequence[Attestation],
        need: CastingNeed,
        requests: Sequence[VoiceRequest],
    ) -> tuple[Voice, ...]:
        self.needs.append(need)
        self.requests.append(requests)
        if self.refuse:
            raise ApplicationError(
                code="NO_ELIGIBLE_VOICE", message="no voice may sing", http_status=422
            )
        return ()


class Engraver(EngraverInterface):
    def __init__(self, installed: bool = True) -> None:
        self.installed = installed
        self.located = 0

    def locate(self) -> str:
        self.located += 1
        if not self.installed:
            raise ApplicationError(
                code="ENGRAVER_NOT_FOUND", message="no LilyPond", http_status=500
            )
        return "/usr/bin/lilypond"

    def engrave(self, source: str) -> SheetEngraving:
        raise AssertionError("pre-flight never engraves")


class Renderer(AccompanimentRendererInterface):
    def __init__(self, installed: bool = True) -> None:
        self.installed = installed
        self.located = 0

    def locate(self) -> str:
        self.located += 1
        if not self.installed:
            raise ApplicationError(
                code="RENDERER_NOT_FOUND", message="no FluidSynth", http_status=500
            )
        return "/usr/bin/fluidsynth"

    def render(self, midi: bytes) -> RenderedAudio:
        raise AssertionError("pre-flight never renders")


class Singer(SingerInterface):
    def __init__(self, installed: bool = True) -> None:
        self.installed = installed
        self.located = 0

    def locate(self) -> str:
        self.located += 1
        if not self.installed:
            raise ApplicationError(
                code="SINGER_NOT_FOUND", message="no DiffSinger", http_status=500
            )
        return "/opt/venv/bin/python"

    def require(self, voice: Voice) -> None:
        raise AssertionError("pre-flight never asks about a voice")

    def sing(self, script: str, voice: Voice) -> RenderedAudio:
        raise AssertionError("pre-flight never sings")


class Mixer(MixMasterInterface):
    def __init__(self, installed: bool = True) -> None:
        self.installed = installed
        self.located = 0

    def locate(self) -> str:
        self.located += 1
        if not self.installed:
            raise ApplicationError(
                code="MASTERING_NOT_CONFIGURED", message="no ffmpeg", http_status=500
            )
        return "/usr/bin/ffmpeg"

    def mix(self, stems: Sequence[MixStem], seconds: float) -> RenderedAudio:
        raise AssertionError("pre-flight never mixes")

    def master(self, wav: bytes, gain_db: float, true_peak_limit: float) -> RenderedAudio:
        raise AssertionError("pre-flight never masters")


def album(genre: str = "pop", **settings: object) -> BookBrief:
    return BookBrief(
        BookKind.ALBUM,
        "a long drive",
        5_000_000,
        album=AlbumSpec(genre, **settings),  # type: ignore[arg-type]
    )


def preflight(
    caster: Caster | None = None,
    engraver: Engraver | None = None,
    renderer: Renderer | None = None,
    singer: Singer | None = None,
    mixer: Mixer | None = None,
) -> AlbumPreflight:
    return AlbumPreflight(
        GENRES,
        Bank(),
        caster or Caster(),
        engraver or Engraver(),
        renderer or Renderer(),
        singer or Singer(),
        mixer or Mixer(),
    )


def test_an_album_that_can_be_made_passes() -> None:
    preflight().check(album(), release=False)


def test_the_casting_probe_asks_for_any_voice_that_may_sing_a_pop_album() -> None:
    caster = Caster()
    preflight(caster).check(album(), release=False)
    assert caster.needs == [CastingNeed(release=False, religious=False, explicit=False)]
    assert caster.requests == [(VoiceRequest(None, None),)]


def test_a_release_an_explicit_album_and_a_religious_genre_are_part_of_the_need() -> None:
    caster = Caster()
    preflight(caster).check(album("gospel", explicit=True), release=True)
    assert caster.needs == [CastingNeed(release=True, religious=True, explicit=True)]


def test_an_unknown_genre_is_refused_before_the_casting_and_the_engraver_are_asked() -> None:
    caster, engraver = Caster(), Engraver()
    with pytest.raises(ApplicationError) as refused:
        preflight(caster, engraver).check(album("polka"), release=False)
    assert refused.value.code == "GENRE_UNKNOWN"
    assert caster.needs == [] and engraver.located == 0


def test_a_missing_engraver_is_refused_before_casting() -> None:
    caster = Caster()
    with pytest.raises(ApplicationError) as refused:
        preflight(caster, Engraver(installed=False)).check(album(), release=False)
    assert refused.value.code == "ENGRAVER_NOT_FOUND"
    assert caster.needs == []


def test_a_casting_that_cannot_succeed_is_refused_with_the_casters_error() -> None:
    with pytest.raises(ApplicationError) as refused:
        preflight(Caster(refuse=True)).check(album(), release=False)
    assert refused.value.code == "NO_ELIGIBLE_VOICE"


def test_a_book_that_is_not_an_album_has_nothing_to_check() -> None:
    caster, engraver = Caster(), Engraver()
    preflight(caster, engraver).check(BookBrief(BookKind.NOVEL, "a heist", 5_000_000), release=True)
    assert caster.needs == [] and engraver.located == 0


def test_a_release_needs_the_renderer_and_a_run_with_no_release_does_not() -> None:
    renderer = Renderer()
    preflight(renderer=renderer).check(album(), release=False)
    assert renderer.located == 0
    preflight(renderer=renderer).check(album(), release=True)
    assert renderer.located == 1


def test_a_release_without_a_renderer_is_refused_before_casting() -> None:
    caster = Caster()
    with pytest.raises(ApplicationError) as refused:
        preflight(caster, renderer=Renderer(installed=False)).check(album(), release=True)
    assert refused.value.code == "RENDERER_NOT_FOUND"
    assert caster.needs == []


def test_a_release_needs_the_singer_and_a_run_with_no_release_does_not() -> None:
    singer = Singer()
    preflight(singer=singer).check(album(), release=False)
    assert singer.located == 0
    preflight(singer=singer).check(album(), release=True)
    assert singer.located == 1


def test_a_release_without_a_singer_is_refused_before_casting() -> None:
    caster = Caster()
    with pytest.raises(ApplicationError) as refused:
        preflight(caster, singer=Singer(installed=False)).check(album(), release=True)
    assert refused.value.code == "SINGER_NOT_FOUND"
    assert caster.needs == []


def test_a_release_needs_ffmpeg_and_a_run_with_no_release_does_not() -> None:
    mixer = Mixer()
    preflight(mixer=mixer).check(album(), release=False)
    assert mixer.located == 0
    preflight(mixer=mixer).check(album(), release=True)
    assert mixer.located == 1


def test_a_release_without_ffmpeg_is_refused_before_casting() -> None:
    caster = Caster()
    with pytest.raises(ApplicationError) as refused:
        preflight(caster, mixer=Mixer(installed=False)).check(album(), release=True)
    assert refused.value.code == "MASTERING_NOT_CONFIGURED"
    assert caster.needs == []
