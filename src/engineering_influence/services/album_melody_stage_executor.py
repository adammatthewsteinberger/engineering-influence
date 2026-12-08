# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""The melody stage of an album: each song's tune drafted, checked and kept as a score. A stored song is not drafted again."""

import asyncio
import json
from collections.abc import Callable
from typing import ClassVar

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.genre_profile_library_interface import (
    GenreProfileLibraryInterface,
)
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.interfaces.voice_bank_interface import VoiceBankInterface
from engineering_influence.models.book_run import BookRun
from engineering_influence.models.budget import Budget
from engineering_influence.models.music.album_spec import AlbumSpec
from engineering_influence.models.music.genre_profile import GenreProfile
from engineering_influence.models.music.harmony import Harmony
from engineering_influence.models.music.lyric_sheet import LyricSheet
from engineering_influence.models.music.song_plan import SongPlan
from engineering_influence.models.music.voice_profile import VoiceProfile
from engineering_influence.models.stage_report import StageReport
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.interfaces.album_melody_check_interface import (
    AlbumMelodyCheckInterface,
)
from engineering_influence.services.interfaces.harmony_parser_interface import (
    HarmonyParserInterface,
)
from engineering_influence.services.interfaces.lyric_sheet_parser_interface import (
    LyricSheetParserInterface,
)
from engineering_influence.services.interfaces.melody_parser_interface import (
    MelodyParserInterface,
)
from engineering_influence.services.interfaces.model_song_melody_drafter_interface import (
    ModelSongMelodyDrafterInterface,
)
from engineering_influence.services.interfaces.music_xml_writer_interface import (
    MusicXmlWriterInterface,
)
from engineering_influence.services.interfaces.score_assembler_interface import (
    ScoreAssemblerInterface,
)
from engineering_influence.services.interfaces.score_json_interface import ScoreJsonInterface
from engineering_influence.services.interfaces.spend_guard_interface import SpendGuardInterface
from engineering_influence.services.interfaces.tracklist_parser_interface import (
    TracklistParserInterface,
)


class AlbumMelodyStageExecutor(StageExecutorInterface):
    """Each song's tune is drafted from the stored words and chords and the cast voice's range, read into notes,
    joined with the words and chords into a score and checked: the notes must sing every syllable once, the MusicXML
    writer must be able to write them, and the prosody, range and form checks must not block. A song that fails is
    drafted again with the problems quoted, up to three drafts; if the third fails too the stage stops and names it. A
    passing song is stored as ``score/song_NN.json`` (the file every later stage reads) and ``score/song_NN.musicxml``,
    the MusicXML first, so a stored score always has its sheet."""

    STAGE: ClassVar[str] = AlbumRecipes.MELODY_STAGE
    DRAFT_ATTEMPTS: ClassVar[int] = 3
    GAVE_UP: ClassVar[str] = "ALBUM_MELODY_INVALID"
    MAX_PROBLEMS_SHOWN: ClassVar[int] = 5

    def __init__(
        self,
        artifacts: ArtifactStoreInterface,
        tracklists: TracklistParserInterface,
        drafter: ModelSongMelodyDrafterInterface,
        sheets: LyricSheetParserInterface,
        harmonies: HarmonyParserInterface,
        melodies: MelodyParserInterface,
        assembler: ScoreAssemblerInterface,
        check: AlbumMelodyCheckInterface,
        scores: ScoreJsonInterface,
        sheet_music: MusicXmlWriterInterface,
        genres: GenreProfileLibraryInterface,
        bank: VoiceBankInterface,
        guards: Callable[[Budget], SpendGuardInterface],
    ) -> None:
        """Read the run's artifacts, draft with `drafter` under a guard from `guards`, and store what `scores` and `sheet_music` write."""
        self._artifacts = artifacts
        self._tracklists = tracklists
        self._drafter = drafter
        self._sheets = sheets
        self._harmonies = harmonies
        self._melodies = melodies
        self._assembler = assembler
        self._check = check
        self._scores = scores
        self._sheet_music = sheet_music
        self._genres = genres
        self._bank = bank
        self._guards = guards

    async def execute(self, run: BookRun, attempt: int) -> StageReport:
        """Draft the songs that are not stored yet, or raise to stop the run."""
        album = run.brief.album
        if album is None:
            raise ApplicationError(
                code="STAGE_KIND_UNSUPPORTED",
                message="the melody stage is for an album",
                http_status=422,
            )
        profile = await asyncio.to_thread(self._genres.get, album.genre)
        songs = self._tracklists.parse(await self._read(run, "tracklist.md")).songs
        cast = self._cast(await self._read(run, "cast.json"))
        ranges = {bank.id: bank.range for bank in await asyncio.to_thread(self._bank.banks)}
        guard = self._guards(
            run.budget
        )  # one guard for every song and repair, so the cap is shared
        stored = set(await asyncio.to_thread(self._artifacts.names, run.run_id))
        for plan in songs:
            name = f"score/song_{plan.number:02d}"
            if f"{name}.json" in stored:
                continue
            voice = self._voice(cast, plan.number, ranges)
            sheet = self._sheets.parse(await self._read(run, f"lyrics/song_{plan.number:02d}.json"))
            harmony = self._harmonies.parse(
                await self._read(run, f"harmony/song_{plan.number:02d}.json"), plan.time
            )
            score, sheet_music = await self._song(
                run, guard, album, plan, sheet, harmony, voice, profile
            )
            for suffix, text in ((".musicxml", sheet_music), (".json", score)):
                if (
                    name + suffix in stored
                ):  # a run that stopped between the two puts keeps the sheet it wrote
                    continue
                await asyncio.to_thread(
                    self._artifacts.put, run.run_id, name + suffix, text.encode("utf-8")
                )
        return StageReport()

    async def _song(
        self,
        run: BookRun,
        guard: SpendGuardInterface,
        album: AlbumSpec,
        plan: SongPlan,
        sheet: LyricSheet,
        harmony: Harmony,
        voice: VoiceProfile,
        profile: GenreProfile,
    ) -> tuple[str, str]:
        findings = ""
        for number in range(1, self.DRAFT_ATTEMPTS + 1):
            try:
                answer = await asyncio.to_thread(
                    self._drafter.draft,
                    run,
                    guard,
                    album,
                    plan,
                    sheet,
                    harmony,
                    voice,
                    profile,
                    number,
                    findings,
                )
            except ApplicationError as error:
                # A section that ran out of tries fails this draft, not the stage: the song is drafted again with
                # the reason. Any other error (an unusable answer, spend, the provider) stops the stage as before.
                if error.code != self.GAVE_UP:
                    raise
                findings = error.message
                continue
            try:
                score = self._assembler.assemble(
                    sheet, harmony, self._melodies.parse(answer), plan.key, plan.time, plan.tempo
                )
                sheet_music = self._sheet_music.write(score)
            except ApplicationError as error:
                problems: tuple[str, ...] = (error.message,)
            else:
                problems = self._check.problems(score, voice)
                if not problems:
                    return self._scores.dumps(score), sheet_music
            # Each redraft is told why the draft before it failed, so it corrects those problems rather than guessing.
            findings = "; ".join(problems[: self.MAX_PROBLEMS_SHOWN])
        raise ApplicationError(
            code="ALBUM_MELODY_INVALID",
            message=f"song {plan.number}: {findings}",
            http_status=422,
        )

    def _cast(self, text: str) -> dict[int, str]:
        """The voice id cast for each song, from the cast stage's file."""
        try:
            return {int(entry["song"]): str(entry["voice"]) for entry in json.loads(text)["voices"]}
        except (ValueError, KeyError, TypeError) as error:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {self.STAGE!r} needs a cast.json it can read: {error}",
                http_status=409,
            ) from error

    def _voice(
        self, cast: dict[int, str], number: int, ranges: dict[str, VoiceProfile]
    ) -> VoiceProfile:
        """The range of the voice cast for the song, or an error when the cast stage chose none or the bank has gone."""
        voice = cast.get(number)
        if voice is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {self.STAGE!r} needs a voice for song {number} in cast.json",
                http_status=409,
            )
        found = ranges.get(voice.partition(":")[0])
        if found is None:
            raise ApplicationError(
                code="VOICEBANK_UNKNOWN",
                message=f"the voice {voice!r} cast for song {number} is not in the voice registry "
                "(ei voices list shows what is); run the cast stage again",
                http_status=422,
            )
        return found

    async def _read(self, run: BookRun, name: str) -> str:
        data = await asyncio.to_thread(self._artifacts.get, run.run_id, name)
        if data is None:
            raise ApplicationError(
                code="STAGE_INPUT_MISSING",
                message=f"stage {run.stage!r} needs {name}, which this run has not stored",
                http_status=409,
            )
        return data.decode("utf-8")
