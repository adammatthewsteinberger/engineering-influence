# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Chooses what does a run's stages: the offline placeholder, or a model, only when told to."""

import importlib
import os
import shutil
import sys
from collections.abc import Callable, Mapping
from datetime import date
from pathlib import Path
from types import ModuleType

import httpx

from engineering_influence import __version__
from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.audit.temp_project_manuscript_auditor import (
    TempProjectManuscriptAuditor,
)
from engineering_influence.infrastructure.author.toml_author_profile_loader import (
    TomlAuthorProfileLoader,
)
from engineering_influence.infrastructure.book_build.temp_project_manuscript_builder import (
    TempProjectManuscriptBuilder,
)
from engineering_influence.infrastructure.bundled_scripture import BundledScripture
from engineering_influence.infrastructure.canon.command_canon_check import CommandCanonCheck
from engineering_influence.infrastructure.covers.unavailable_album_cover import (
    UnavailableAlbumCover,
)
from engineering_influence.infrastructure.deterministic_stage_executor import (
    DeterministicStageExecutor,
)
from engineering_influence.infrastructure.engraving.lilypond_engraver import LilyPondEngraver
from engineering_influence.infrastructure.engraving.pypdf_songbook_binder import (
    PypdfSongbookBinder,
)
from engineering_influence.infrastructure.epub.epubcheck_runner import EpubcheckRunner
from engineering_influence.infrastructure.epub.temporary_screenplay_epub_writer import (
    TemporaryScreenplayEpubWriter,
)
from engineering_influence.infrastructure.epub.zip_epub_package import ZipEpubPackage
from engineering_influence.infrastructure.mastering.ffmpeg_ebur128_meter import FfmpegEbur128Meter
from engineering_influence.infrastructure.mastering.ffmpeg_mix_master import FfmpegMixMaster
from engineering_influence.infrastructure.mastering.ffmpeg_release_encoder import (
    FfmpegReleaseEncoder,
)
from engineering_influence.infrastructure.mastering.process_album_tool_versions import (
    ProcessAlbumToolVersions,
)
from engineering_influence.infrastructure.mastering.wave_audio_inspector import WaveAudioInspector
from engineering_influence.infrastructure.models.anthropic_model import AnthropicModel
from engineering_influence.infrastructure.models.openai_compatible_model import (
    OpenAICompatibleModel,
)
from engineering_influence.infrastructure.models.toml_model_catalog_loader import (
    TomlModelCatalogLoader,
)
from engineering_influence.infrastructure.models.toml_model_profile_loader import (
    TomlModelProfileLoader,
)
from engineering_influence.infrastructure.music_profiles.toml_genre_profile_library import (
    TomlGenreProfileLibrary,
)
from engineering_influence.infrastructure.narration.ffmpeg_audio_encoder import FfmpegAudioEncoder
from engineering_influence.infrastructure.narration.pronunciation_file import PronunciationFile
from engineering_influence.infrastructure.process.process_runner import ProcessRunner
from engineering_influence.infrastructure.prompt_library.toml_prompt_library import (
    TomlPromptLibrary,
)
from engineering_influence.infrastructure.pronunciation.cmu_dict_pronunciations import (
    CmuDictPronunciations,
)
from engineering_influence.infrastructure.publishing.pypdf_pdf_inspector import PypdfPdfInspector
from engineering_influence.infrastructure.research.brave_search_provider import (
    BraveSearchProvider,
)
from engineering_influence.infrastructure.research.html_text_extractor import HtmlTextExtractor
from engineering_influence.infrastructure.research.http_source_fetcher import HttpSourceFetcher
from engineering_influence.infrastructure.research.searxng_search_provider import (
    SearxngSearchProvider,
)
from engineering_influence.infrastructure.security.public_https_url_pinner import (
    PublicHttpsUrlPinner,
)
from engineering_influence.infrastructure.security.public_https_url_policy import (
    PublicHttpsUrlPolicy,
)
from engineering_influence.infrastructure.singing.command_vocal_measurer import (
    CommandVocalMeasurer,
)
from engineering_influence.infrastructure.singing.command_vocal_polish import CommandVocalPolish
from engineering_influence.infrastructure.singing.diffsinger_singer import DiffSingerSinger
from engineering_influence.infrastructure.singing.onnx_voicebank_singer import OnnxVoicebankSinger
from engineering_influence.infrastructure.skills.directory_skill_files import DirectorySkillFiles
from engineering_influence.infrastructure.skills.toml_skill_lock_store import TomlSkillLockStore
from engineering_influence.infrastructure.skills.toml_skill_parser import TomlSkillParser
from engineering_influence.infrastructure.synthesis.fluidsynth_renderer import FluidSynthRenderer
from engineering_influence.infrastructure.tools.bundled_ffmpeg_finder import BundledFfmpegFinder
from engineering_influence.infrastructure.tools.http_mcp_transport_factory import (
    HttpMcpTransportFactory,
)
from engineering_influence.infrastructure.tools.interfaces.mcp_server_sandbox_interface import (
    McpServerSandboxInterface,
)
from engineering_influence.infrastructure.tools.mcp_server_sandbox import McpServerSandbox
from engineering_influence.infrastructure.tools.path_executable_finder import PathExecutableFinder
from engineering_influence.infrastructure.tools.sha256_file_hasher import Sha256FileHasher
from engineering_influence.infrastructure.tools.stdio_mcp_transport_factory import (
    StdioMcpTransportFactory,
)
from engineering_influence.infrastructure.tools.toml_tool_lock_store import TomlToolLockStore
from engineering_influence.infrastructure.typesetting.latex_compiler import LatexCompiler
from engineering_influence.infrastructure.typesetting.latex_screenplay_typesetter import (
    LatexScreenplayTypesetter,
)
from engineering_influence.infrastructure.video.openrouter_video_generator import (
    OpenRouterVideoGenerator,
)
from engineering_influence.infrastructure.voice_bank.toml_voice_bank import TomlVoiceBank
from engineering_influence.interfaces.accompaniment_renderer_interface import (
    AccompanimentRendererInterface,
)
from engineering_influence.interfaces.album_cover_interface import AlbumCoverInterface
from engineering_influence.interfaces.album_tool_versions_interface import (
    AlbumToolVersionsInterface,
)
from engineering_influence.interfaces.artifact_store_interface import ArtifactStoreInterface
from engineering_influence.interfaces.audio_inspector_interface import AudioInspectorInterface
from engineering_influence.interfaces.audiobook_cover_interface import AudiobookCoverInterface
from engineering_influence.interfaces.book_publisher_interface import BookPublisherInterface
from engineering_influence.interfaces.engraver_interface import EngraverInterface
from engineering_influence.interfaces.executable_finder_interface import ExecutableFinderInterface
from engineering_influence.interfaces.genre_profile_library_interface import (
    GenreProfileLibraryInterface,
)
from engineering_influence.interfaces.journal_interface import JournalInterface
from engineering_influence.interfaces.loudness_meter_interface import LoudnessMeterInterface
from engineering_influence.interfaces.manuscript_builder_interface import ManuscriptBuilderInterface
from engineering_influence.interfaces.mix_master_interface import MixMasterInterface
from engineering_influence.interfaces.model_interface import ModelInterface
from engineering_influence.interfaces.publish_pipeline_interface import PublishPipelineInterface
from engineering_influence.interfaces.release_encoder_interface import ReleaseEncoderInterface
from engineering_influence.interfaces.search_provider_interface import SearchProviderInterface
from engineering_influence.interfaces.secret_provider_interface import SecretProviderInterface
from engineering_influence.interfaces.singer_interface import SingerInterface
from engineering_influence.interfaces.source_fetcher_interface import SourceFetcherInterface
from engineering_influence.interfaces.stage_executor_interface import StageExecutorInterface
from engineering_influence.interfaces.stage_guidance_interface import StageGuidanceInterface
from engineering_influence.interfaces.tool_interface import ToolInterface
from engineering_influence.interfaces.video_generator_interface import VideoGeneratorInterface
from engineering_influence.interfaces.vocal_measurer_interface import VocalMeasurerInterface
from engineering_influence.interfaces.vocal_polish_interface import VocalPolishInterface
from engineering_influence.interfaces.voice_bank_interface import VoiceBankInterface
from engineering_influence.models.author_profile import AuthorProfile
from engineering_influence.models.book_kind import BookKind
from engineering_influence.models.model_profile import ModelProfile
from engineering_influence.models.provider_descriptor import ProviderDescriptor
from engineering_influence.models.tool_limits import ToolLimits
from engineering_influence.models.tool_lock import ToolLock
from engineering_influence.models.tool_loop_limits import ToolLoopLimits
from engineering_influence.runtime.controller_book_publisher import ControllerBookPublisher
from engineering_influence.runtime.controller_publish_pipeline import ControllerPublishPipeline
from engineering_influence.runtime.interfaces.stage_executor_runtime_interface import (
    StageExecutorRuntimeInterface,
)
from engineering_influence.runtime.narrator_selector import NarratorSelector
from engineering_influence.services.acx_export_stage_executor import AcxExportStageExecutor
from engineering_influence.services.album_arrange_stage_executor import (
    AlbumArrangeStageExecutor,
)
from engineering_influence.services.album_artwork_stage_executor import AlbumArtworkStageExecutor
from engineering_influence.services.album_concept_check import AlbumConceptCheck
from engineering_influence.services.album_engrave_stage_executor import AlbumEngraveStageExecutor
from engineering_influence.services.album_harmony_check import AlbumHarmonyCheck
from engineering_influence.services.album_harmony_stage_executor import (
    AlbumHarmonyStageExecutor,
)
from engineering_influence.services.album_lyrics_check import AlbumLyricsCheck
from engineering_influence.services.album_lyrics_stage_executor import AlbumLyricsStageExecutor
from engineering_influence.services.album_master_stage_executor import AlbumMasterStageExecutor
from engineering_influence.services.album_melody_check import AlbumMelodyCheck
from engineering_influence.services.album_melody_stage_executor import AlbumMelodyStageExecutor
from engineering_influence.services.album_mix_stage_executor import AlbumMixStageExecutor
from engineering_influence.services.album_output_checks import AlbumOutputChecks
from engineering_influence.services.album_package_stage_executor import AlbumPackageStageExecutor
from engineering_influence.services.album_polish_vocals_stage_executor import (
    AlbumPolishVocalsStageExecutor,
)
from engineering_influence.services.album_preflight import AlbumPreflight
from engineering_influence.services.album_recipes import AlbumRecipes
from engineering_influence.services.album_render_band_stage_executor import (
    AlbumRenderBandStageExecutor,
)
from engineering_influence.services.album_sing_stage_executor import AlbumSingStageExecutor
from engineering_influence.services.arranger import Arranger
from engineering_influence.services.ask_model import AskModel
from engineering_influence.services.assemble_stage_executor import AssembleStageExecutor
from engineering_influence.services.audiobook_outline_stage_executor import (
    AudiobookOutlineStageExecutor,
)
from engineering_influence.services.audiobook_packager import AudiobookPackager
from engineering_influence.services.audit_stage_executor import AuditStageExecutor
from engineering_influence.services.book_config_writer import BookConfigWriter
from engineering_influence.services.build_screenplay_epub_stage_executor import (
    BuildScreenplayEpubStageExecutor,
)
from engineering_influence.services.build_stage_executor import BuildStageExecutor
from engineering_influence.services.call_model import CallModel
from engineering_influence.services.canon_check_stage_executor import CanonCheckStageExecutor
from engineering_influence.services.canon_finding_parser import CanonFindingParser
from engineering_influence.services.cast_stage_executor import CastStageExecutor
from engineering_influence.services.chapter_cleaner import ChapterCleaner
from engineering_influence.services.content_policy import ContentPolicy
from engineering_influence.services.content_policy_stage_executor import (
    ContentPolicyStageExecutor,
)
from engineering_influence.services.context_assembler import ContextAssembler
from engineering_influence.services.continuity_checker import ContinuityChecker
from engineering_influence.services.cost_estimator import CostEstimator
from engineering_influence.services.create_run import CreateRun
from engineering_influence.services.dash_rewriter import DashRewriter
from engineering_influence.services.diff_singer_script import DiffSingerScript
from engineering_influence.services.draft_stage_executor import DraftStageExecutor
from engineering_influence.services.drum_grooves import DrumGrooves
from engineering_influence.services.fact_check_stage_executor import FactCheckStageExecutor
from engineering_influence.services.fact_claim_parser import FactClaimParser
from engineering_influence.services.fallback_search_provider import FallbackSearchProvider
from engineering_influence.services.fetch_url_tool import FetchUrlTool
from engineering_influence.services.fitting_model import FittingModel
from engineering_influence.services.form_checker import FormChecker
from engineering_influence.services.fountain_answer_screen import FountainAnswerScreen
from engineering_influence.services.fountain_page_estimate import FountainPageEstimate
from engineering_influence.services.fountain_parser import FountainParser
from engineering_influence.services.genre_profile_parser import GenreProfileParser
from engineering_influence.services.harmony_checker import HarmonyChecker
from engineering_influence.services.harmony_json import HarmonyJson
from engineering_influence.services.harmony_parser import HarmonyParser
from engineering_influence.services.interfaces.album_preflight_interface import (
    AlbumPreflightInterface,
)
from engineering_influence.services.interfaces.cost_estimator_interface import (
    CostEstimatorInterface,
)
from engineering_influence.services.interfaces.tool_server_fleet_interface import (
    ToolServerFleetInterface,
)
from engineering_influence.services.json_object_reader import JsonObjectReader
from engineering_influence.services.kind_stage_executor import KindStageExecutor
from engineering_influence.services.lily_pond_source import LilyPondSource
from engineering_influence.services.local_default_model import LocalDefaultModel
from engineering_influence.services.lock_shooting_script_stage_executor import (
    LockShootingScriptStageExecutor,
)
from engineering_influence.services.lock_stage_guidance import LockStageGuidance
from engineering_influence.services.lock_tool_grants import LockToolGrants
from engineering_influence.services.lyric_checker import LyricChecker
from engineering_influence.services.lyric_sheet_json import LyricSheetJson
from engineering_influence.services.lyric_sheet_parser import LyricSheetParser
from engineering_influence.services.lyric_syllabifier import LyricSyllabifier
from engineering_influence.services.manuscript_project import ManuscriptProject
from engineering_influence.services.mastering_gate import MasteringGate
from engineering_influence.services.mcp_client_factory import McpClientFactory
from engineering_influence.services.mcp_server_launcher import McpServerLauncher
from engineering_influence.services.mcp_tool_factory import McpToolFactory
from engineering_influence.services.melody_parser import MelodyParser
from engineering_influence.services.metadata_parser import MetadataParser
from engineering_influence.services.metric_grid import MetricGrid
from engineering_influence.services.midi_writer import MidiWriter
from engineering_influence.services.mix_levels import MixLevels
from engineering_influence.services.model_json import ModelJson
from engineering_influence.services.model_scene_drafter import ModelSceneDrafter
from engineering_influence.services.model_scene_reviser import ModelSceneReviser
from engineering_influence.services.model_song_call import ModelSongCall
from engineering_influence.services.model_song_harmony_drafter import ModelSongHarmonyDrafter
from engineering_influence.services.model_song_lyrics_drafter import ModelSongLyricsDrafter
from engineering_influence.services.model_song_melody_drafter import ModelSongMelodyDrafter
from engineering_influence.services.model_source_digester import ModelSourceDigester
from engineering_influence.services.model_stage_executor import ModelStageExecutor
from engineering_influence.services.music_xml_writer import MusicXmlWriter
from engineering_influence.services.narration_gate import NarrationGate
from engineering_influence.services.narration_stage_executor import NarrationStageExecutor
from engineering_influence.services.narration_text import NarrationText
from engineering_influence.services.no_stage_guidance import NoStageGuidance
from engineering_influence.services.nonfiction_output_checks import NonfictionOutputChecks
from engineering_influence.services.nonfiction_recipes import NonfictionRecipes
from engineering_influence.services.nonfiction_revision_passes import NonfictionRevisionPasses
from engineering_influence.services.note_splitter import NoteSplitter
from engineering_influence.services.novel_draft_checks import NovelDraftChecks
from engineering_influence.services.novel_output_checks import NovelOutputChecks
from engineering_influence.services.novel_recipes import NovelRecipes
from engineering_influence.services.novel_revision_passes import NovelRevisionPasses
from engineering_influence.services.outline_parser import OutlineParser
from engineering_influence.services.pitch_speller import PitchSpeller
from engineering_influence.services.prosody_checker import ProsodyChecker
from engineering_influence.services.quality_report import QualityReport
from engineering_influence.services.range_checker import RangeChecker
from engineering_influence.services.read_skill_tool import ReadSkillTool
from engineering_influence.services.reference_parser import ReferenceParser
from engineering_influence.services.release_papers import ReleasePapers
from engineering_influence.services.render_screenplay_stage_executor import (
    RenderScreenplayStageExecutor,
)
from engineering_influence.services.revision_report_stage_executor import (
    RevisionReportStageExecutor,
)
from engineering_influence.services.revision_report_writer import RevisionReportWriter
from engineering_influence.services.revision_stage_executor import RevisionStageExecutor
from engineering_influence.services.rhyme_classifier import RhymeClassifier
from engineering_influence.services.rhyme_key_finder import RhymeKeyFinder
from engineering_influence.services.rhyme_scheme_finder import RhymeSchemeFinder
from engineering_influence.services.run_tool_loop import RunToolLoop
from engineering_influence.services.scene_card_list import SceneCardList
from engineering_influence.services.scene_pass_stage_executor import ScenePassStageExecutor
from engineering_influence.services.score_assembler import ScoreAssembler
from engineering_influence.services.score_json import ScoreJson
from engineering_influence.services.screenplay_assemble_stage_executor import (
    ScreenplayAssembleStageExecutor,
)
from engineering_influence.services.screenplay_assembler import ScreenplayAssembler
from engineering_influence.services.screenplay_beat_position_check import (
    ScreenplayBeatPositionCheck,
)
from engineering_influence.services.screenplay_bible_context import ScreenplayBibleContext
from engineering_influence.services.screenplay_dialogue_source_check import (
    ScreenplayDialogueSourceCheck,
)
from engineering_influence.services.screenplay_draft_stage_executor import (
    ScreenplayDraftStageExecutor,
)
from engineering_influence.services.screenplay_epub_package import ScreenplayEpubPackage
from engineering_influence.services.screenplay_latex_source import ScreenplayLatexSource
from engineering_influence.services.screenplay_length import ScreenplayLength
from engineering_influence.services.screenplay_output_checks import ScreenplayOutputChecks
from engineering_influence.services.screenplay_recipes import ScreenplayRecipes
from engineering_influence.services.screenplay_revise_stage_executor import (
    ScreenplayReviseStageExecutor,
)
from engineering_influence.services.screenplay_section_check import ScreenplaySectionCheck
from engineering_influence.services.screenplay_title_parser import ScreenplayTitleParser
from engineering_influence.services.scripture_checker import ScriptureChecker
from engineering_influence.services.scripture_draft_checks import ScriptureDraftChecks
from engineering_influence.services.section_label_reader import SectionLabelReader
from engineering_influence.services.server_activator import ServerActivator
from engineering_influence.services.shooting_lock_codec import ShootingLockCodec
from engineering_influence.services.shooting_lock_planner import ShootingLockPlanner
from engineering_influence.services.shooting_revision_marks import ShootingRevisionMarks
from engineering_influence.services.shooting_script_renderer import ShootingScriptRenderer
from engineering_influence.services.shot_list_builder import ShotListBuilder
from engineering_influence.services.skill_lock_verifier import SkillLockVerifier
from engineering_influence.services.song_chart import SongChart
from engineering_influence.services.song_sections import SongSections
from engineering_influence.services.source_digest_stage_executor import SourceDigestStageExecutor
from engineering_influence.services.speech_normalizer import SpeechNormalizer
from engineering_influence.services.spend_guard import SpendGuard
from engineering_influence.services.stage_executor_router import StageExecutorRouter
from engineering_influence.services.story_bible_parser import StoryBibleParser
from engineering_influence.services.syllable_rhythm import SyllableRhythm
from engineering_influence.services.syllable_stress import SyllableStress
from engineering_influence.services.tool_lock_verifier import ToolLockVerifier
from engineering_influence.services.tool_registry import ToolRegistry
from engineering_influence.services.tool_runner import ToolRunner
from engineering_influence.services.tool_server_fleet import ToolServerFleet
from engineering_influence.services.tracklist_check import TracklistCheck
from engineering_influence.services.tracklist_parser import TracklistParser
from engineering_influence.services.verbatim_dashes import VerbatimDashes
from engineering_influence.services.video_cost import VideoCost
from engineering_influence.services.video_stage_executor import VideoStageExecutor
from engineering_influence.services.vocal_gate import VocalGate
from engineering_influence.services.voice_caster import VoiceCaster
from engineering_influence.services.voice_eligibility import VoiceEligibility
from engineering_influence.services.voicebank_parser import VoicebankParser
from engineering_influence.services.web_search_tool import WebSearchTool
from engineering_influence.services.word_grouper import WordGrouper
from engineering_influence.services.word_phonemes import WordPhonemes


class StageExecutorRuntime(StageExecutorRuntimeInterface):
    """``EI_STAGE_EXECUTOR`` picks ``local`` (the default), ``model`` or ``deterministic``.

    ``local`` is free: ``LocalDefaultModel`` is an open-source model served on this machine, with a SearXNG on
    ``http://127.0.0.1:8888`` for the research stage unless ``EI_SEARXNG_URL`` or ``BRAVE_SEARCH_API_KEY`` says
    otherwise. It needs no profile or catalog file, and building it contacts nothing: a missing server shows when a
    stage calls it (``ei doctor`` checks first). ``deterministic`` is the offline placeholder, for tests and
    for trying the plumbing with no model at all.

    ``model`` spends money, so it is never inferred from a profile file being there. It needs
    ``EI_STAGE_MODEL_PROFILE`` (the profile's name), ``EI_MODEL_PROFILES`` and ``EI_MODEL_CATALOG``
    (the files ``ei doctor --models`` checks), the profile's key, and a web search for the
    research stage: ``EI_SEARXNG_URL`` (a SearXNG instance, tried first), ``BRAVE_SEARCH_API_KEY``
    (Brave, the backup, or the only search when there is no instance), or both. Anything missing, an unknown
    profile, no price in force today, or a key that would cross a network in clear stops the
    process at start, before any call is made. The price is looked up once, at start.

    ``EI_TOOL_LOCK`` names a tool lock ([TOOL_LOCK.md](../../../docs/TOOL_LOCK.md)). Its servers are
    started and verified here, a changed one stops the process, and a stage is offered only the
    locked tools the lock grants it.

    ``EI_AUTHOR_PROFILE`` names the author's own details ([BOOKS_AND_KDP.md](../../../docs/BOOKS_AND_KDP.md)),
    which the assemble stage writes into the book's config; they are never sent to a model.

    ``EI_SKILL_LOCK`` names a skill lock ([SKILLS.md](../../../docs/SKILLS.md)). Each skill enabled for a
    stage is checked against its hash here, before any tool server is started, and a changed one stops the
    process; a stage's prompt then carries only the skills the lock enables for it.
    """

    CONNECT_TIMEOUT_SECONDS = 10.0
    RESEARCH_TIMEOUT_SECONDS = 30.0
    SERVER_SESSION_SECONDS = 4 * 3600.0
    SERVER_REQUEST_SECONDS = 30.0
    SERVER_MEMORY_BYTES = 2 * 1024**3
    SERVER_DISK_BYTES = 1024**3
    LOCAL_SEARXNG = "http://127.0.0.1:8888"

    def __init__(
        self,
        environment: Mapping[str, str],
        secrets: SecretProviderInterface,
        today: date,
        request_timeout_seconds: float = 1_800.0,
        builder: ManuscriptBuilderInterface | None = None,
        sandbox: McpServerSandboxInterface | None = None,
        importer: Callable[[str], ModuleType] = importlib.import_module,
    ) -> None:
        """Remember the environment, secrets, date, timeout and builder the stage executors are wired with, and the importer that finds a bundled ffmpeg."""
        self._importer = importer
        self._environment = environment
        self._sandbox = sandbox or McpServerSandbox(sys.platform, shutil.which, Path.home())
        self._secrets = secrets
        self._today = today
        self._timeout = request_timeout_seconds
        self._builder = builder
        self._client: httpx.Client | None = None
        self._research_client: httpx.Client | None = None
        self._runner: ToolRunner | None = None
        self._fleet: ToolServerFleet | None = None
        self._free = False
        self._estimator: CostEstimatorInterface | None = None
        self._genres: GenreProfileLibraryInterface | None = None
        self._voices: VoiceBankInterface | None = None

    def build(
        self, artifacts: ArtifactStoreInterface, journal: JournalInterface
    ) -> StageExecutorInterface:
        """The free local model by default, the offline placeholder, or a model of your own when the environment says so."""
        kind = self._environment.get("EI_STAGE_EXECUTOR", "local")
        if kind == "deterministic":
            return DeterministicStageExecutor(artifacts, journal)
        if kind not in ("local", "model"):
            raise ApplicationError(
                code="STAGE_EXECUTOR_UNKNOWN",
                message=f"EI_STAGE_EXECUTOR is {kind!r}; use 'local', 'model' or 'deterministic'",
                http_status=503,
            )
        self._free = kind == "local"
        model = self._local_model() if self._free else self._model()
        guidance, skill_tools = self._guidance()
        lock, fleet = self._locked_servers()
        search, fetcher = self._research()
        tools = ToolRegistry((WebSearchTool(search), FetchUrlTool(fetcher), *skill_tools))
        activator = None if fleet is None else ServerActivator(lock, fleet, tools)
        limits = ToolLoopLimits()
        runner = ToolRunner(tools, journal, limits)
        self._runner = runner
        ask = AskModel(CallModel(model, journal), model)
        prompts = TomlPromptLibrary()
        loop = RunToolLoop(ask, runner, limits)
        outlines = OutlineParser()
        dashes = DashRewriter()
        speech = self._speech()
        voice = NarratorSelector(self._environment)
        metadata = MetadataParser(dashes)
        profile = self._author_profile()
        revisions = NonfictionRevisionPasses()
        novel_revisions = NovelRevisionPasses()
        descriptor = model.describe()
        estimator = CostEstimator(
            descriptor,
            {
                BookKind.NONFICTION: NonfictionRecipes(),
                BookKind.NOVEL: NovelRecipes(),
                BookKind.SCREENPLAY: ScreenplayRecipes(),
                BookKind.ALBUM: AlbumRecipes(),
            },
            CreateRun.PLANS,
        )
        self._estimator = estimator
        drafter = DraftStageExecutor(
            artifacts,
            prompts,
            outlines,
            ContextAssembler(FittingModel(model), prompts.get("context_pack")),
            loop,
            guidance,
            SpendGuard,
            descriptor.context_window,
            descriptor.max_output_tokens,
            tools,
            checks=ScriptureDraftChecks(
                ScriptureChecker(BundledScripture(), ReferenceParser()),
            ),
        )
        novel_drafter = ContentPolicyStageExecutor(
            DraftStageExecutor(
                artifacts,
                prompts,
                outlines,
                ContextAssembler(FittingModel(model), prompts.get("novel_context_pack")),
                loop,
                guidance,
                SpendGuard,
                descriptor.context_window,
                descriptor.max_output_tokens,
                tools,
                NovelRecipes.DRAFT,
                NovelDraftChecks(StoryBibleParser(), ContinuityChecker()),
            ),
            ContentPolicy(),
            descriptor,
        )
        grants = LockToolGrants(lock)
        nonfiction = ModelStageExecutor(
            NonfictionRecipes(),
            prompts,
            artifacts,
            loop,
            tools,
            grants,
            guidance,
            NonfictionOutputChecks(outlines, metadata),
            SpendGuard,
            activator,
        )
        novel = ContentPolicyStageExecutor(
            ModelStageExecutor(
                NovelRecipes(),
                prompts,
                artifacts,
                loop,
                tools,
                grants,
                guidance,
                NovelOutputChecks(StoryBibleParser(), outlines, metadata),
                SpendGuard,
                activator,
            ),
            ContentPolicy(),
            descriptor,
        )
        screenplay = ModelStageExecutor(
            ScreenplayRecipes(),
            prompts,
            artifacts,
            loop,
            tools,
            grants,
            guidance,
            ScreenplayOutputChecks(),
            SpendGuard,
            activator,
        )
        document = ModelJson()
        parser = TracklistParser(document)
        pronunciations = CmuDictPronunciations()
        album = ModelStageExecutor(
            AlbumRecipes(),
            prompts,
            artifacts,
            loop,
            tools,
            grants,
            guidance,
            AlbumOutputChecks(
                parser,
                AlbumConceptCheck(document),
                TracklistCheck(SyllableStress(pronunciations)),
                self.genres(),
            ),
            SpendGuard,
            activator,
            self.genres(),
        )
        cast = CastStageExecutor(
            artifacts, document, parser, self.voice_bank(), VoiceCaster(VoiceEligibility())
        )
        reader, labels = JsonObjectReader(), SectionLabelReader()
        sheets = LyricSheetParser(reader, labels)
        harmonies = HarmonyParser(reader, labels)
        assembler = ScoreAssembler(SyllableStress(pronunciations))
        chart = SongChart(assembler)
        metric = MetricGrid()
        melodies = MelodyParser(reader)
        songs = AlbumMelodyCheck(
            ProsodyChecker(metric), RangeChecker(), HarmonyChecker(metric), FormChecker()
        )
        harmony = AlbumHarmonyStageExecutor(
            artifacts,
            parser,
            ModelSongHarmonyDrafter(
                ModelSongCall(
                    prompts,
                    loop,
                    guidance,
                    tools,
                    ModelSongHarmonyDrafter.TEMPLATE,
                    ModelSongHarmonyDrafter.STAGE,
                    ModelSongHarmonyDrafter.MAX_OUTPUT_TOKENS,
                ),
                chart,
            ),
            sheets,
            harmonies,
            AlbumHarmonyCheck(),
            HarmonyJson(),
            self.genres(),
            SpendGuard,
        )
        melody = AlbumMelodyStageExecutor(
            artifacts,
            parser,
            ModelSongMelodyDrafter(
                ModelSongCall(
                    prompts,
                    loop,
                    guidance,
                    tools,
                    ModelSongMelodyDrafter.TEMPLATE,
                    ModelSongMelodyDrafter.STAGE,
                    ModelSongMelodyDrafter.MAX_OUTPUT_TOKENS,
                ),
                chart,
                metric,
                SongSections(),
                melodies,
                assembler,
                songs,
                SyllableRhythm(metric),
            ),
            sheets,
            harmonies,
            melodies,
            assembler,
            songs,
            ScoreJson(),
            MusicXmlWriter(NoteSplitter(), PitchSpeller()),
            self.genres(),
            self.voice_bank(),
            SpendGuard,
        )
        engrave = AlbumEngraveStageExecutor(
            artifacts,
            parser,
            ScoreJson(),
            LilyPondSource(NoteSplitter(), PitchSpeller(), WordGrouper()),
            self.engraver(),
            PypdfSongbookBinder(),
        )
        arrange = AlbumArrangeStageExecutor(
            artifacts,
            parser,
            ScoreJson(),
            self.genres(),
            Arranger(DrumGrooves()),
            MidiWriter(),
        )
        render_band = AlbumRenderBandStageExecutor(artifacts, parser, self.renderer())
        sing = AlbumSingStageExecutor(
            artifacts,
            parser,
            ScoreJson(),
            DiffSingerScript(
                WordGrouper(),
                WordPhonemes(pronunciations),
                {phone: phone for phone in DiffSingerScript.ARPABET},
            ),
            self.singer(),
            self._render_price(),
        )
        polisher, measurer = self._vocal_polish()
        polish = AlbumPolishVocalsStageExecutor(
            artifacts,
            parser,
            ScoreJson(),
            self.genres(),
            VocalGate(),
            polisher,
            measurer,
            self._render_price(),
        )
        mix = AlbumMixStageExecutor(artifacts, parser, ScoreJson(), MixLevels(), self.mix_master())
        master = AlbumMasterStageExecutor(
            artifacts,
            parser,
            self.mix_master(),
            self.loudness_meter(),
            self.audio_inspector(),
            self._mastering_gate(),
        )
        artwork = AlbumArtworkStageExecutor(artifacts, document, self._album_cover())
        package = AlbumPackageStageExecutor(
            artifacts,
            parser,
            document,
            self.release_encoder(),
            self.album_tool_versions(),
            ReleasePapers(),
            __version__,
        )
        lyrics = AlbumLyricsStageExecutor(
            artifacts,
            parser,
            ModelSongLyricsDrafter(prompts, loop, guidance, tools),
            sheets,
            LyricSyllabifier(SyllableStress(pronunciations)),
            AlbumLyricsCheck(
                LyricChecker(
                    SyllableStress(pronunciations),
                    RhymeSchemeFinder(RhymeKeyFinder(pronunciations), RhymeClassifier()),
                )
            ),
            LyricSheetJson(),
            self.genres(),
            SpendGuard,
        )
        revising: dict[str, dict[BookKind, StageExecutorInterface]] = {}
        for editing in revisions.passes():
            revising.setdefault(editing.stage, {})[BookKind.NONFICTION] = RevisionStageExecutor(
                editing,
                artifacts,
                prompts,
                outlines,
                loop,
                guidance,
                SpendGuard,
                descriptor.context_window,
                descriptor.max_output_tokens,
                tools,
            )
        for editing in novel_revisions.passes():
            # Only the last pass is read against the story bible again: that is the text the book is built from.
            last = editing.output == novel_revisions.final()
            revision = RevisionStageExecutor(
                editing,
                artifacts,
                prompts,
                outlines,
                loop,
                guidance,
                SpendGuard,
                descriptor.context_window,
                descriptor.max_output_tokens,
                tools,
                voice_source="brief.md",
                checks=NovelDraftChecks(StoryBibleParser(), ContinuityChecker()) if last else None,
            )
            revising.setdefault(editing.stage, {})[BookKind.NOVEL] = ContentPolicyStageExecutor(
                revision, ContentPolicy(), descriptor
            )
        fact_checker = FactCheckStageExecutor(
            artifacts,
            prompts,
            outlines,
            loop,
            SpendGuard,
            search,
            fetcher,
            FactClaimParser(),
            descriptor.max_output_tokens,
        )
        manuscript_audit = AuditStageExecutor(
            artifacts,
            TempProjectManuscriptAuditor(self._pipeline),
            ManuscriptProject(artifacts),
        )
        default = KindStageExecutor(
            {
                BookKind.NONFICTION: nonfiction,
                BookKind.NOVEL: novel,
                BookKind.SCREENPLAY: screenplay,
                BookKind.ALBUM: album,
            }
        )
        return StageExecutorRouter(
            default,
            {
                CastStageExecutor.STAGE: KindStageExecutor({BookKind.ALBUM: cast}),
                AlbumLyricsStageExecutor.STAGE: KindStageExecutor({BookKind.ALBUM: lyrics}),
                AlbumHarmonyStageExecutor.STAGE: KindStageExecutor({BookKind.ALBUM: harmony}),
                AlbumMelodyStageExecutor.STAGE: KindStageExecutor({BookKind.ALBUM: melody}),
                AlbumEngraveStageExecutor.STAGE: KindStageExecutor({BookKind.ALBUM: engrave}),
                AlbumArrangeStageExecutor.STAGE: KindStageExecutor({BookKind.ALBUM: arrange}),
                AlbumRenderBandStageExecutor.STAGE: KindStageExecutor(
                    {BookKind.ALBUM: render_band}
                ),
                AlbumSingStageExecutor.STAGE: KindStageExecutor({BookKind.ALBUM: sing}),
                AlbumPolishVocalsStageExecutor.STAGE: KindStageExecutor({BookKind.ALBUM: polish}),
                AlbumMixStageExecutor.STAGE: KindStageExecutor({BookKind.ALBUM: mix}),
                AlbumMasterStageExecutor.STAGE: KindStageExecutor({BookKind.ALBUM: master}),
                AlbumArtworkStageExecutor.STAGE: KindStageExecutor({BookKind.ALBUM: artwork}),
                AlbumPackageStageExecutor.STAGE: KindStageExecutor({BookKind.ALBUM: package}),
                DraftStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.NONFICTION: drafter,
                        BookKind.NOVEL: novel_drafter,
                        BookKind.SCREENPLAY: ScreenplayDraftStageExecutor(
                            artifacts,
                            ModelSceneDrafter(prompts, loop, SpendGuard),
                            SceneCardList(),
                            ScreenplaySectionCheck(FountainParser()),
                            ScreenplayDialogueSourceCheck(FountainParser()),
                            FountainAnswerScreen(FountainParser()),
                            bible=ScreenplayBibleContext(artifacts),
                        ),
                    }
                ),
                ScreenplayReviseStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.SCREENPLAY: ScreenplayReviseStageExecutor(
                            artifacts,
                            ModelSceneReviser(prompts, loop, SpendGuard),
                            SceneCardList(),
                            ScreenplaySectionCheck(FountainParser()),
                            ScreenplayDialogueSourceCheck(FountainParser()),
                        ),
                    }
                ),
                SourceDigestStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.SCREENPLAY: SourceDigestStageExecutor(
                            artifacts,
                            ModelSourceDigester(prompts, loop, SpendGuard),
                        ),
                    }
                ),
                ScreenplayRecipes.STRUCTURE_STAGE: KindStageExecutor(
                    {
                        BookKind.SCREENPLAY: ScenePassStageExecutor(
                            artifacts,
                            ScreenplayRecipes.STRUCTURE_STAGE,
                            ModelSceneReviser(
                                prompts, loop, SpendGuard, "screenplay_pass_structure"
                            ),
                            SceneCardList(),
                            ScreenplaySectionCheck(FountainParser()),
                            lambda card: card.revised(),
                            lambda card: card.structured(),
                        ),
                    }
                ),
                ScreenplayRecipes.DIALOGUE_STAGE: KindStageExecutor(
                    {
                        BookKind.SCREENPLAY: ScenePassStageExecutor(
                            artifacts,
                            ScreenplayRecipes.DIALOGUE_STAGE,
                            ModelSceneReviser(
                                prompts, loop, SpendGuard, "screenplay_pass_dialogue"
                            ),
                            SceneCardList(),
                            ScreenplaySectionCheck(FountainParser()),
                            lambda card: card.structured(),
                            lambda card: card.dialogued(),
                        ),
                    }
                ),
                AudiobookOutlineStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.NONFICTION: AudiobookOutlineStageExecutor(artifacts),
                        BookKind.NOVEL: AudiobookOutlineStageExecutor(artifacts),
                    }
                ),
                RenderScreenplayStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.SCREENPLAY: RenderScreenplayStageExecutor(
                            artifacts,
                            ScreenplayLatexSource(FountainParser()),
                            LatexScreenplayTypesetter(LatexCompiler(), PypdfPdfInspector()),
                            ScreenplayLength(),
                        ),
                    }
                ),
                BuildScreenplayEpubStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.SCREENPLAY: BuildScreenplayEpubStageExecutor(
                            artifacts,
                            ScreenplayEpubPackage(FountainParser()),
                            TemporaryScreenplayEpubWriter(ZipEpubPackage(), EpubcheckRunner()),
                        ),
                    }
                ),
                VideoStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.SCREENPLAY: VideoStageExecutor(
                            artifacts,
                            ShotListBuilder(FountainParser()),
                            VideoCost(),
                            self._video_generator(self._environment),
                        ),
                    }
                ),
                ScreenplayAssembleStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.SCREENPLAY: ScreenplayAssembleStageExecutor(
                            artifacts,
                            SceneCardList(),
                            ScreenplayAssembler(FountainParser()),
                            FountainParser(),
                            ScreenplayBeatPositionCheck(
                                FountainPageEstimate(FountainParser()),
                                ScreenplayOutputChecks.DEFAULT_TARGET_PAGES,
                            ),
                            ScreenplayTitleParser(),
                        ),
                    }
                ),
                LockShootingScriptStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.SCREENPLAY: LockShootingScriptStageExecutor(
                            artifacts,
                            SceneCardList(),
                            FountainParser(),
                            ShootingLockPlanner(),
                            ShootingLockCodec(),
                            ShootingScriptRenderer(FountainParser()),
                            ShootingRevisionMarks(FountainParser()),
                        ),
                    }
                ),
                RevisionReportStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.SCREENPLAY: RevisionReportStageExecutor(
                            artifacts,
                            SceneCardList(),
                            ShootingLockCodec(),
                            RevisionReportWriter(),
                        ),
                    }
                ),
                CanonCheckStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.SCREENPLAY: CanonCheckStageExecutor(
                            CommandCanonCheck.from_environment(self._environment),
                            CanonFindingParser(),
                            self._environment.get("EI_SCREENPLAY_CANON_BLOCKING", "")
                            .strip()
                            .lower()
                            in ("1", "true", "yes"),
                        ),
                    }
                ),
                **{stage: KindStageExecutor(by_kind) for stage, by_kind in revising.items()},
                FactCheckStageExecutor.STAGE: KindStageExecutor(
                    {BookKind.NONFICTION: fact_checker}
                ),
                AcxExportStageExecutor.STAGE: KindStageExecutor(
                    {
                        kind: AcxExportStageExecutor(
                            artifacts,
                            outlines,
                            NarrationText(speech),
                            MetadataParser(dashes),
                            profile.author if profile is not None else "",
                            voice.narrator(),
                            NarrationGate(),
                            self._cover_maker(),
                            voice.reason(),
                        )
                        for kind in (BookKind.NONFICTION, BookKind.NOVEL)
                    }
                ),
                NarrationStageExecutor.STAGE: KindStageExecutor(
                    {
                        kind: NarrationStageExecutor(
                            artifacts,
                            outlines,
                            voice.narrator(),
                            NarrationText(speech),
                            NarrationGate(),
                            MetadataParser(dashes),
                            profile.author if profile is not None else "",
                            AudiobookPackager(
                                artifacts, FfmpegAudioEncoder(), self._group_minutes()
                            ),
                            voice.reason(),
                        )
                        for kind in (BookKind.NONFICTION, BookKind.NOVEL)
                    }
                ),
                AssembleStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.NONFICTION: AssembleStageExecutor(
                            artifacts,
                            outlines,
                            metadata,
                            ChapterCleaner(dashes),
                            BookConfigWriter(),
                            profile,
                            FactCheckStageExecutor.OUTPUT,
                        ),
                        # A novel is assembled from its last editing pass, and keeps the dashes its prose has:
                        # only non-fiction refuses them.
                        BookKind.NOVEL: AssembleStageExecutor(
                            artifacts,
                            outlines,
                            metadata,
                            ChapterCleaner(VerbatimDashes()),
                            BookConfigWriter(),
                            profile,
                            novel_revisions.final(),
                        ),
                    }
                ),
                AuditStageExecutor.STAGE: KindStageExecutor(
                    {
                        BookKind.NONFICTION: manuscript_audit,
                        BookKind.NOVEL: manuscript_audit,
                    },
                    fallback=default,
                ),
                BuildStageExecutor.STAGE: BuildStageExecutor(
                    artifacts,
                    self._book_builder(),
                    ManuscriptProject(artifacts),
                    QualityReport(),
                    estimator,
                ),
            },
        )

    def close(self) -> None:
        """Close the HTTP client and the tool threads behind a model-backed executor, if built."""
        if self._runner is not None:
            self._runner.close()
            self._runner = None
        if self._fleet is not None:
            self._fleet.close()
            self._fleet = None
        for client in (self._client, self._research_client):
            if client is not None:
                client.close()
        self._client = None
        self._research_client = None

    @staticmethod
    def _pipeline(root: Path) -> PublishPipelineInterface:
        """The acceptance pipeline for the project at ``root``.

        The publishing libraries (Pillow, numpy, the PDF readers) are imported here, when an audit runs, so a
        process that never audits a book does not need the ``publishing`` extra.
        """
        from engineering_influence.runtime.publishing_controller_factory import (
            PublishingControllerFactory,
        )

        return ControllerPublishPipeline(PublishingControllerFactory().create(root))

    def _book_builder(self) -> ManuscriptBuilderInterface:
        """The builder a test injected, or the real one.

        The real one builds every book as the pipeline does. It builds a strict release only when
        ``EI_BUILD_STRICT_RELEASE`` is ``1``, ``true`` or ``yes``: a strict release needs the author's pricing inputs,
        which a run cannot invent, so without them a missing price is a warning in the quality report.
        """
        if self._builder is not None:
            return self._builder
        return TempProjectManuscriptBuilder(self._publisher, strict_release=self.strict_release())

    def model(self) -> ModelInterface:
        """The model the environment names (``local`` or ``model``), without building any stage, for a caller that only needs to ask it.

        The evaluation's judge is built this way, from an environment whose ``EI_STAGE_MODEL_PROFILE`` names the judge's
        profile. The offline placeholder has no model and is refused. Close the runtime when the model is no longer needed.
        """
        kind = self._environment.get("EI_STAGE_EXECUTOR", "local")
        if kind not in ("local", "model"):
            raise ApplicationError(
                code="STAGE_EXECUTOR_UNKNOWN",
                message=f"EI_STAGE_EXECUTOR is {kind!r}; a model needs 'local' or 'model'",
                http_status=503,
            )
        self._free = kind == "local"
        return self._local_model() if self._free else self._model()

    def genres(self) -> GenreProfileLibraryInterface:
        """The genre profiles shipped with the package, then any in the folders ``EI_GENRE_PROFILES`` names."""
        if self._genres is None:
            self._genres = TomlGenreProfileLibrary(
                GenreProfileParser(), self._folders("EI_GENRE_PROFILES")
            )
        return self._genres

    def voice_bank(self) -> VoiceBankInterface:
        """The voicebank catalog shipped with the package, then any in the folders ``EI_VOICE_CATALOGS`` names, and
        the attestations in the file ``EI_VOICES_ATTESTATIONS`` names."""
        if self._voices is None:
            named = self._environment.get("EI_VOICES_ATTESTATIONS", "").strip()
            self._voices = TomlVoiceBank(
                VoicebankParser(),
                self._folders("EI_VOICE_CATALOGS"),
                Path(named) if named else None,
            )
        return self._voices

    def album_preflight(self) -> AlbumPreflightInterface:
        """The checks an album gets before its run is saved: its genre, LilyPond and a voice that may sing it."""
        return AlbumPreflight(
            self.genres(),
            self.voice_bank(),
            VoiceCaster(VoiceEligibility()),
            self.engraver(),
            self.renderer(),
            self.singer(),
            self.mix_master(),
        )

    def singer(self) -> SingerInterface:
        """The singer ``EI_SINGER`` names, run as a subprocess and never imported.

        ``diffsinger`` (the default) runs DiffSinger from the checkout ``EI_DIFFSINGER_HOME`` names with the interpreter
        ``EI_DIFFSINGER_PYTHON`` names. ``onnx`` sings with the ONNX models a bank ships for OpenUtau, as every bank in
        the catalog does: the banks are in ``EI_VOICEBANKS``, the vocoders they name in ``EI_VOCODERS``, and the
        interpreter, which needs onnxruntime, numpy and pyyaml, is ``EI_SINGER_PYTHON``. Either interpreter is the first
        ``python3`` on ``PATH`` when unset."""
        name = self._environment.get("EI_SINGER", "").strip().lower() or "diffsinger"
        if name == "onnx":
            return OnnxVoicebankSinger(
                ProcessRunner(),
                PathExecutableFinder(),
                self._environment.get("EI_VOICEBANKS", "").strip() or None,
                self._environment.get("EI_VOCODERS", "").strip() or None,
                self._environment.get("EI_SINGER_PYTHON", "").strip() or None,
                environ=self._environment,
            )
        if name != "diffsinger":
            raise ApplicationError(
                code="SINGER_NOT_FOUND",
                message=f"EI_SINGER is {name!r}: use diffsinger (the default) or onnx",
                http_status=500,
            )
        home = self._environment.get("EI_DIFFSINGER_HOME", "").strip()
        python = self._environment.get("EI_DIFFSINGER_PYTHON", "").strip()
        return DiffSingerSinger(
            ProcessRunner(),
            PathExecutableFinder(),
            home or None,
            python or None,
            environ=self._environment,
        )

    def mix_master(self) -> MixMasterInterface:
        """ffmpeg, which sums the stems and sets the level; it runs as a subprocess, never imported."""
        return FfmpegMixMaster(
            ProcessRunner(),
            self._ffmpeg_finder(),
            self.audio_inspector(),
            command=self._ffmpeg(),
            environ=self._environment,
        )

    def release_encoder(self) -> ReleaseEncoderInterface:
        """ffmpeg, which encodes a master as FLAC, a dithered 16-bit WAV and an MP3 preview."""
        return FfmpegReleaseEncoder(
            ProcessRunner(),
            self._ffmpeg_finder(),
            command=self._ffmpeg(),
            environ=self._environment,
        )

    def album_tool_versions(self) -> AlbumToolVersionsInterface:
        """Asks ffmpeg, LilyPond and FluidSynth which versions they are, for the release manifest."""
        finder = self._ffmpeg_finder()
        return ProcessAlbumToolVersions(
            ProcessRunner(),
            finder,
            {
                "ffmpeg": (self._ffmpeg(), "-version"),
                "lilypond": (
                    self._environment.get("EI_LILYPOND", "").strip() or "lilypond",
                    "--version",
                ),
                "fluidsynth": (
                    self._environment.get("EI_FLUIDSYNTH", "").strip() or "fluidsynth",
                    "--version",
                ),
            },
            environ=self._environment,
        )

    def loudness_meter(self) -> LoudnessMeterInterface:
        """ffmpeg's ebur128 filter, which reads the loudness and the true peak."""
        return FfmpegEbur128Meter(
            ProcessRunner(),
            self._ffmpeg_finder(),
            command=self._ffmpeg(),
            environ=self._environment,
        )

    def audio_inspector(self) -> AudioInspectorInterface:
        """The reader that looks through a WAV for clipping, silence and bad samples."""
        return WaveAudioInspector()

    def _ffmpeg(self) -> str:
        """The ffmpeg ``EI_FFMPEG`` names, else ``ffmpeg``, which the finder takes to be the bundled one or the one on ``PATH``."""
        return self._environment.get("EI_FFMPEG", "").strip() or "ffmpeg"

    def _ffmpeg_finder(self) -> ExecutableFinderInterface:
        """Looks ffmpeg up only when it is wanted, the ``audiobook`` extra's first."""
        return BundledFfmpegFinder(self._importer, PathExecutableFinder())

    def _mastering_gate(self) -> MasteringGate:
        """The gate at the loudness ``EI_MASTER_LUFS`` names (-14 by default) and the true-peak ceiling ``EI_MASTER_TRUE_PEAK`` names (-1.0)."""
        try:
            return MasteringGate(
                self._number("EI_MASTER_LUFS", -14.0), self._number("EI_MASTER_TRUE_PEAK", -1.0)
            )
        except ValueError as error:
            raise ApplicationError(
                code="MASTERING_NOT_CONFIGURED",
                message=f"EI_MASTER_LUFS or EI_MASTER_TRUE_PEAK is out of range: {error}",
                http_status=500,
            ) from error

    def _number(self, name: str, default: float) -> float:
        value = self._environment.get(name, "").strip()
        if not value:
            return default
        try:
            return float(value)
        except ValueError as error:
            raise ApplicationError(
                code="MASTERING_NOT_CONFIGURED",
                message=f"{name} {value!r} is not a number",
                http_status=500,
            ) from error

    def _vocal_polish(self) -> tuple[VocalPolishInterface | None, VocalMeasurerInterface | None]:
        """The polish program ``EI_VOCAL_POLISH`` names and the checks program ``EI_VOCAL_QC`` names, or neither when
        no polish program is set, in which case every song keeps its sung guide. Both run as subprocesses."""
        polish = self._environment.get("EI_VOCAL_POLISH", "").strip()
        if not polish:
            return None, None
        checks = self._environment.get("EI_VOCAL_QC", "").strip()
        return (
            CommandVocalPolish(
                ProcessRunner(), PathExecutableFinder(), polish, environ=self._environment
            ),
            CommandVocalMeasurer(
                ProcessRunner(), PathExecutableFinder(), checks or None, environ=self._environment
            ),
        )

    def _render_price(self) -> int:
        """Micro-dollars to sing one second (``EI_RENDER_MICRO_USD_PER_SECOND``); 0 for a local engine, the default."""
        value = self._environment.get("EI_RENDER_MICRO_USD_PER_SECOND", "").strip()
        if not value:
            return 0
        if not (value.isascii() and value.isdigit()):
            raise ApplicationError(
                code="SINGER_NOT_FOUND",
                message=f"EI_RENDER_MICRO_USD_PER_SECOND {value!r} is not a whole number of micro-dollars",
                http_status=500,
            )
        return int(value)

    def renderer(self) -> AccompanimentRendererInterface:
        """FluidSynth, found on ``PATH`` or at the path ``EI_FLUIDSYNTH`` names, playing the SoundFont ``EI_SOUNDFONT`` names
        (or the first usual install path that has one); it runs as a subprocess, never imported."""
        named = self._environment.get("EI_FLUIDSYNTH", "").strip()
        font = self._environment.get("EI_SOUNDFONT", "").strip()
        return FluidSynthRenderer(
            ProcessRunner(),
            PathExecutableFinder(),
            soundfont=font or None,
            command=named or "fluidsynth",
            environ=self._environment,
        )

    def engraver(self) -> EngraverInterface:
        """LilyPond, found on ``PATH`` or at the path ``EI_LILYPOND`` names; it runs as a subprocess, never imported."""
        named = self._environment.get("EI_LILYPOND", "").strip()
        return LilyPondEngraver(
            ProcessRunner(),
            PathExecutableFinder(),
            PypdfPdfInspector(),
            command=named or "lilypond",
            environ=self._environment,
        )

    def _folders(self, name: str) -> tuple[Path, ...]:
        """The folders a variable lists, separated as a PATH is."""
        value = self._environment.get(name, "")
        return tuple(Path(part) for part in value.split(os.pathsep) if part.strip())

    def estimator(self) -> CostEstimatorInterface | None:
        """What a book is expected to cost with the model this runtime built, or None when no model is used."""
        return self._estimator

    def strict_release(self) -> bool:
        """Whether ``EI_BUILD_STRICT_RELEASE`` asks the build stage for a strict release (``1``, ``true`` or ``yes``)."""
        return self._environment.get("EI_BUILD_STRICT_RELEASE", "").strip().lower() in (
            "1",
            "true",
            "yes",
        )

    def author_profile(self) -> AuthorProfile | None:
        """The author's details ``EI_AUTHOR_PROFILE`` names, or None; a named file that is not a profile is refused."""
        return self._author_profile()

    @staticmethod
    def _publisher(root: Path) -> BookPublisherInterface:
        """The publisher for the book project at ``root``: every gate, and the release bundle.

        The publishing libraries are imported here, when a book is built, so a process that never builds one does
        not need the ``publishing`` extra, a TeX toolchain or epubcheck.
        """
        from engineering_influence.runtime.publishing_controller_factory import (
            PublishingControllerFactory,
        )

        return ControllerBookPublisher(PublishingControllerFactory().create(root))

    def _author_profile(self) -> AuthorProfile | None:
        """The author's details from the file ``EI_AUTHOR_PROFILE`` names, if it names one.

        A profile is read only when it is named, so a stray file in the working directory adds nothing to a
        book. A named file that is missing, or is not a profile, stops the process at start, before any call
        is made. The details go into the book's config and are never sent to a model.
        """
        named = self._environment.get("EI_AUTHOR_PROFILE", "").strip()
        if not named:
            return None
        profile = TomlAuthorProfileLoader().load(Path(named))
        if profile is None:
            raise ApplicationError(
                code="AUTHOR_PROFILE_MISSING",
                message=f"EI_AUTHOR_PROFILE names {named}, which does not exist",
                http_status=503,
            )
        return profile

    def _guidance(self) -> tuple[StageGuidanceInterface, tuple[ToolInterface, ...]]:
        """The skills in the lock that ``EI_SKILL_LOCK`` names, checked against their hashes.

        A lock is read only when it is named, so a stray file in the working directory adds nothing
        to a prompt. A skill that is not the text the lock approved stops the process at start, before
        any tool server is started or any call is made. The skills are read once, here, so every stage of
        the run sees the same text. The second thing returned is the read-only ``read_skill`` tool, which
        serves the reference sections of those same verified skills to the stages that list them.
        """
        named = self._environment.get("EI_SKILL_LOCK", "").strip()
        if not named:
            return NoStageGuidance(), ()
        path = Path(named)
        lock = TomlSkillLockStore().load(path)
        if lock is None:
            raise ApplicationError(
                code="SKILL_LOCK_MISSING",
                message=f"EI_SKILL_LOCK names {named}, which does not exist",
                http_status=503,
            )
        verifier = SkillLockVerifier(DirectorySkillFiles(), TomlSkillParser())
        skills = verifier.verified(lock, path.parent / "skills")
        guidance = LockStageGuidance(lock, skills, TomlPromptLibrary().get("skill_guidance"))
        return guidance, (ReadSkillTool(skills),)

    def _locked_servers(self) -> tuple[ToolLock, ToolServerFleetInterface | None]:
        """The servers in the lock that ``EI_TOOL_LOCK`` names: their files verified here, each started when a
        stage first needs it.

        A lock is read only when it is named: a stray file in the working directory starts nothing.
        A server that is not what the lock approved stops the process at start.
        """
        named = self._environment.get("EI_TOOL_LOCK", "").strip()
        if not named:
            return ToolLock(), None
        lock = TomlToolLockStore().load(Path(named))
        if lock is None:
            raise ApplicationError(
                code="TOOL_LOCK_MISSING",
                message=f"EI_TOOL_LOCK names {named}, which does not exist",
                http_status=503,
            )
        limits = ToolLimits(
            timeout_seconds=self.SERVER_SESSION_SECONDS,
            max_memory_bytes=self.SERVER_MEMORY_BYTES,
            max_disk_bytes=self.SERVER_DISK_BYTES,
        )
        launcher = McpServerLauncher(
            StdioMcpTransportFactory(
                limits,
                self._environment,
                self._sandbox,
            ),
            HttpMcpTransportFactory(
                self._server_client,
                PublicHttpsUrlPinner(PublicHttpsUrlPolicy()),
                self._environment,
                self.SERVER_REQUEST_SECONDS,
                self.SERVER_SESSION_SECONDS,
            ),
            McpClientFactory("engineering-influence", __version__, self.SERVER_REQUEST_SECONDS),
            ToolLockVerifier(Sha256FileHasher()),
        )
        fleet = ToolServerFleet(launcher, McpToolFactory())
        fleet.verify(lock)
        self._fleet = fleet
        return lock, fleet

    def _server_client(self) -> httpx.Client:
        """A client for one remote tool server: it owns its connection pool and is closed with the session."""
        return httpx.Client(
            timeout=httpx.Timeout(self.SERVER_REQUEST_SECONDS, connect=self.CONNECT_TIMEOUT_SECONDS)
        )

    @staticmethod
    def _album_cover() -> AlbumCoverInterface:
        """The album's cover painter, or one that says how to install Pillow in an install without it.

        Pillow is imported here, when the stage executors are wired, so a worker that never makes an album still starts
        without it (the ``publishing`` extra).
        """
        try:
            from engineering_influence.infrastructure.covers.gradient_album_cover import (
                GradientAlbumCover,
            )
        except ModuleNotFoundError:
            return UnavailableAlbumCover()
        return GradientAlbumCover()

    @staticmethod
    def _cover_maker() -> AudiobookCoverInterface | None:
        """The maker of the ACX square cover, or none in an install without Pillow (the ``publishing`` extra).

        Pillow is imported here, when the stages are wired, so a worker that never builds a book still starts without
        it. With no maker the ``audiobook`` stage reports the cover as missing (``ACX_COVER_MISSING``) and goes on.
        """
        try:
            from engineering_influence.infrastructure.covers.square_audiobook_cover import (
                SquareAudiobookCover,
            )
        except ModuleNotFoundError:
            return None
        return SquareAudiobookCover()

    def audiobook_status(self) -> str:
        """One line on what the audiobook phase will do: the narrator, and the packaging or why it will be skipped."""
        return NarratorSelector(self._environment).status()

    def _speech(self) -> SpeechNormalizer:
        """The speech normalizer, with the author's respellings from ``EI_NARRATOR_PRONUNCIATIONS`` if one is named."""
        named = self._environment.get("EI_NARRATOR_PRONUNCIATIONS", "").strip()
        words = PronunciationFile(Path(named).expanduser()).load() if named else None
        return SpeechNormalizer(words)

    def _group_minutes(self) -> float:
        """Minutes of audio to pack into one retail MP3 (``EI_AUDIOBOOK_GROUP_MINUTES``); 0 keeps a file a chapter."""
        value = self._environment.get("EI_AUDIOBOOK_GROUP_MINUTES", "").strip()
        try:
            return max(0.0, float(value)) if value else 0.0
        except ValueError as error:
            raise ApplicationError(
                code="NARRATOR_UNAVAILABLE",
                message=f"EI_AUDIOBOOK_GROUP_MINUTES {value!r} is not a number",
                http_status=503,
            ) from error

    @staticmethod
    def _video_generator(environment: Mapping[str, str]) -> VideoGeneratorInterface | None:
        """The hosted video model for a screenplay: none unless ``EI_VIDEO_PROVIDER`` names one.

        ``openrouter`` submits each shot to OpenRouter's video API with ``EI_OPENROUTER_API_KEY``. A provider named
        without its key is refused, rather than a film that quietly skips the video it was asked for.
        """
        name = environment.get("EI_VIDEO_PROVIDER", "").strip()
        if not name:
            return None
        key = environment.get("EI_OPENROUTER_API_KEY", "").strip()
        if name == "openrouter" and key:
            return OpenRouterVideoGenerator(
                httpx.Client(timeout=httpx.Timeout(120.0, connect=10.0)), key
            )
        raise ApplicationError(
            code="VIDEO_PROVIDER_UNAVAILABLE",
            message=(
                f"the video provider {name!r} needs EI_OPENROUTER_API_KEY and is one of: openrouter"
            ),
            http_status=503,
        )

    def _research(self) -> tuple[SearchProviderInterface, SourceFetcherInterface]:
        """The web search and the page reader, which the research stage and the fact checker share."""
        client = httpx.Client(
            timeout=httpx.Timeout(
                self.RESEARCH_TIMEOUT_SECONDS, connect=self.CONNECT_TIMEOUT_SECONDS
            )
        )
        self._research_client = client
        fetcher = HttpSourceFetcher(
            client, PublicHttpsUrlPinner(PublicHttpsUrlPolicy()), HtmlTextExtractor()
        )
        return self._search(client), fetcher

    def _search(self, client: httpx.Client) -> SearchProviderInterface:
        """SearXNG first when ``EI_SEARXNG_URL`` is set, Brave behind it when its key is set."""
        providers: list[SearchProviderInterface] = []
        address = self._environment.get("EI_SEARXNG_URL", "").strip()
        if address:
            try:
                providers.append(SearxngSearchProvider(client, address))
            except ValueError as error:
                raise ApplicationError(
                    code="STAGE_SEARXNG_URL_INVALID",
                    message=f"EI_SEARXNG_URL is not usable: {error}",
                    http_status=503,
                ) from error
        brave_key = self._brave_key()
        if brave_key:
            providers.append(BraveSearchProvider(client, brave_key))
        if not providers and self._free:
            providers.append(SearxngSearchProvider(client, self.LOCAL_SEARXNG))
        if not providers:
            raise ApplicationError(
                code="STAGE_SEARCH_NOT_CONFIGURED",
                message="the research stage needs a web search: set EI_SEARXNG_URL (a SearXNG "
                "instance) or BRAVE_SEARCH_API_KEY",
                http_status=503,
            )
        if len(providers) == 1:
            return providers[0]
        return FallbackSearchProvider(providers[0], providers[1])

    def _brave_key(self) -> str:
        try:
            return self._secrets.require("BRAVE_SEARCH_API_KEY").strip()
        except ApplicationError:
            return ""

    def _local_model(self) -> ModelInterface:
        free = LocalDefaultModel(self._environment)
        profile = free.profile()
        client = httpx.Client(
            timeout=httpx.Timeout(self._timeout, connect=self.CONNECT_TIMEOUT_SECONDS)
        )
        self._client = client
        return self._adapter(client, profile, "", free.descriptor())

    def _model(self) -> ModelInterface:
        name = self._required("EI_STAGE_MODEL_PROFILE")
        profiles_path = self._required("EI_MODEL_PROFILES")
        catalog_path = self._required("EI_MODEL_CATALOG")
        profiles = TomlModelProfileLoader().load(Path(profiles_path))
        profile = next((p for p in profiles if p.name == name), None)
        if profile is None:
            known = ", ".join(sorted(p.name for p in profiles))
            raise ApplicationError(
                code="STAGE_MODEL_PROFILE_UNKNOWN",
                message=f"no profile named {name!r} in {profiles_path} (it has: {known})",
                http_status=503,
            )
        if profile.sends_key_in_clear():
            raise ApplicationError(
                code="STAGE_MODEL_KEY_IN_CLEAR",
                message=f"profile {name!r} would send its key over plain http to another host",
                http_status=503,
            )
        descriptor = (
            TomlModelCatalogLoader()
            .load(Path(catalog_path))
            .descriptor(profile.provider, profile.model, self._today)
        )
        key = self._secrets.require(profile.api_key_env) if profile.requires_key() else ""
        client = httpx.Client(
            timeout=httpx.Timeout(self._timeout, connect=self.CONNECT_TIMEOUT_SECONDS)
        )
        self._client = client
        return self._adapter(client, profile, key, descriptor)

    @staticmethod
    def _adapter(
        client: httpx.Client, profile: ModelProfile, key: str, descriptor: ProviderDescriptor
    ) -> ModelInterface:
        if profile.adapter == "anthropic":
            return AnthropicModel(client, key, descriptor, profile.base_url)
        return OpenAICompatibleModel(
            client,
            key,
            descriptor,
            profile.base_url,
            profile.output_cap_field,
            profile.reasoning_effort,
        )

    def _required(self, name: str) -> str:
        value = self._environment.get(name, "").strip()
        if not value:
            raise ApplicationError(
                code="STAGE_MODEL_NOT_CONFIGURED",
                message=f"EI_STAGE_EXECUTOR=model needs {name}",
                http_status=503,
            )
        return value
