# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""What can be known about an album before any money is spent on it."""

from engineering_influence.interfaces.accompaniment_renderer_interface import (
    AccompanimentRendererInterface,
)
from engineering_influence.interfaces.engraver_interface import EngraverInterface
from engineering_influence.interfaces.genre_profile_library_interface import (
    GenreProfileLibraryInterface,
)
from engineering_influence.interfaces.mix_master_interface import MixMasterInterface
from engineering_influence.interfaces.singer_interface import SingerInterface
from engineering_influence.interfaces.voice_bank_interface import VoiceBankInterface
from engineering_influence.models.book_brief import BookBrief
from engineering_influence.models.music.casting_need import CastingNeed
from engineering_influence.models.music.voice_request import VoiceRequest
from engineering_influence.services.cast_stage_executor import CastStageExecutor
from engineering_influence.services.interfaces.album_preflight_interface import (
    AlbumPreflightInterface,
)
from engineering_influence.services.interfaces.voice_caster_interface import VoiceCasterInterface


class AlbumPreflight(AlbumPreflightInterface):
    """The checks run in the order a mistake is cheapest to fix: the genre (a typo), LilyPond (an install), FluidSynth with
    a SoundFont, DiffSinger and ffmpeg (installs, asked only of a release, which is the only run that makes sound), then the voices (a
    licence). Each raises the same error the stage that would have hit it raises, so a person sees the same
    message a few seconds into the run instead of after the concept and the tracklist were paid for.

    The casting probe asks whether any voice may sing under the album's need (a release, a religious genre, explicit
    words). It does not resolve the brief's ``voice`` preference or read the concept, which the cast stage still does, so
    a concept that turns out religious or political can still be refused there.
    """

    def __init__(
        self,
        genres: GenreProfileLibraryInterface,
        bank: VoiceBankInterface,
        caster: VoiceCasterInterface,
        engraver: EngraverInterface,
        renderer: AccompanimentRendererInterface,
        singer: SingerInterface,
        mixer: MixMasterInterface,
    ) -> None:
        """Check against `genres`, the voices in `bank` (cast by `caster`), the LilyPond `engraver` finds, the `renderer`, the `singer` and the `mixer`."""
        self._genres = genres
        self._bank = bank
        self._caster = caster
        self._engraver = engraver
        self._renderer = renderer
        self._singer = singer
        self._mixer = mixer

    def check(self, brief: BookBrief, release: bool) -> None:
        """Raise when the album cannot be made; do nothing for another kind of book."""
        album = brief.album
        if album is None:
            return
        self._genres.get(album.genre)
        self._engraver.locate()
        if release:
            self._renderer.locate()
            self._singer.locate()
            self._mixer.locate()
        need = CastingNeed(
            release=release,
            religious=album.genre in CastStageExecutor.RELIGIOUS_GENRES,
            explicit=album.explicit,
        )
        self._caster.cast(
            self._bank.banks(), self._bank.attestations(), need, (VoiceRequest(None, None),)
        )
