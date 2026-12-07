# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Compose the command-line application."""

import os
import shutil
import sys
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from engineering_influence import __version__
from engineering_influence.controllers.interfaces.run_controller_interface import (
    RunControllerInterface,
)
from engineering_influence.controllers.project_controller import ProjectController
from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.infrastructure.bible_library.filesystem_bible_library import (
    FilesystemBibleLibrary,
)
from engineering_influence.infrastructure.in_memory_ledger import InMemoryLedger
from engineering_influence.infrastructure.in_memory_queue import InMemoryQueue
from engineering_influence.infrastructure.plugins.directory_plugin_folder_reader import (
    DirectoryPluginFolderReader,
)
from engineering_influence.infrastructure.plugins.json_marketplace_parser import (
    JsonMarketplaceParser,
)
from engineering_influence.infrastructure.plugins.lazy_bundle_fetcher import LazyBundleFetcher
from engineering_influence.infrastructure.plugins.toml_plugin_index_parser import (
    TomlPluginIndexParser,
)
from engineering_influence.infrastructure.plugins.toml_plugin_lock_store import (
    TomlPluginLockStore,
)
from engineering_influence.infrastructure.plugins.toml_plugin_parser import TomlPluginParser
from engineering_influence.infrastructure.plugins.toml_plugin_writer import TomlPluginWriter
from engineering_influence.infrastructure.skills.directory_skill_files import DirectorySkillFiles
from engineering_influence.infrastructure.skills.file_skill_source import FileSkillSource
from engineering_influence.infrastructure.skills.new_file_skill_sink import NewFileSkillSink
from engineering_influence.infrastructure.skills.toml_skill_lock_store import TomlSkillLockStore
from engineering_influence.infrastructure.skills.toml_skill_parser import TomlSkillParser
from engineering_influence.infrastructure.skills.toml_skill_writer import TomlSkillWriter
from engineering_influence.infrastructure.source_library.filesystem_source_library import (
    FilesystemSourceLibrary,
)
from engineering_influence.infrastructure.system_keep_awake import SystemKeepAwake
from engineering_influence.infrastructure.tools.interfaces.mcp_server_sandbox_interface import (
    McpServerSandboxInterface,
)
from engineering_influence.infrastructure.tools.lazy_remote_transport_factory import (
    LazyRemoteTransportFactory,
)
from engineering_influence.infrastructure.tools.mcp_server_sandbox import McpServerSandbox
from engineering_influence.infrastructure.tools.path_executable_finder import PathExecutableFinder
from engineering_influence.infrastructure.tools.sha256_file_hasher import Sha256FileHasher
from engineering_influence.infrastructure.tools.stdio_mcp_transport_factory import (
    StdioMcpTransportFactory,
)
from engineering_influence.infrastructure.tools.toml_tool_lock_store import TomlToolLockStore
from engineering_influence.infrastructure.voice_bank.toml_training_corpora import (
    TomlTrainingCorpora,
)
from engineering_influence.infrastructure.voice_bank.toml_voice_bank import TomlVoiceBank
from engineering_influence.interactions.acp.interfaces.application_interface import (
    AcpApplicationInterface,
)
from engineering_influence.interactions.cli.acp_cli import AcpCli
from engineering_influence.interactions.cli.book_cli import BookCli
from engineering_influence.interactions.cli.cli_application import CliApplication
from engineering_influence.interactions.cli.db_cli import DbCli
from engineering_influence.interactions.cli.doctor_cli import DoctorCli
from engineering_influence.interactions.cli.evaluate_cli import EvaluateCli
from engineering_influence.interactions.cli.interfaces.cli_application_interface import (
    CliApplicationInterface,
)
from engineering_influence.interactions.cli.plugins_cli import PluginsCli
from engineering_influence.interactions.cli.run_cli import RunCli
from engineering_influence.interactions.cli.serve_cli import ServeCli
from engineering_influence.interactions.cli.skills_cli import SkillsCli
from engineering_influence.interactions.cli.tools_cli import ToolsCli
from engineering_influence.interactions.cli.voices_cli import VoicesCli
from engineering_influence.interfaces.bundle_fetcher_interface import BundleFetcherInterface
from engineering_influence.interfaces.local_book_creator_interface import (
    LocalBookCreatorInterface,
)
from engineering_influence.interfaces.mcp_remote_transport_factory_interface import (
    McpRemoteTransportFactoryInterface,
)
from engineering_influence.interfaces.model_probe_interface import ModelProbeInterface
from engineering_influence.interfaces.queue_interface import QueueInterface
from engineering_influence.interfaces.release_evaluator_interface import (
    ReleaseEvaluatorInterface,
)
from engineering_influence.interfaces.run_repository_interface import RunRepositoryInterface
from engineering_influence.interfaces.schema_migrator_interface import SchemaMigratorInterface
from engineering_influence.interfaces.search_provider_interface import SearchProviderInterface
from engineering_influence.interfaces.secret_provider_interface import SecretProviderInterface
from engineering_influence.models.bible_card import BibleCard
from engineering_influence.models.source_entry import SourceEntry
from engineering_influence.models.tool_limits import ToolLimits
from engineering_influence.models.tool_lock import ToolLock
from engineering_influence.runtime.interfaces.cli_runtime_interface import CliRuntimeInterface
from engineering_influence.runtime.interfaces.publishing_controller_factory_interface import (
    PublishingControllerFactoryInterface,
)
from engineering_influence.runtime.serve_starter import ServeStarter
from engineering_influence.services.bible_card_parser import BibleCardParser
from engineering_influence.services.bible_intake import BibleIntake
from engineering_influence.services.brief_reader import BriefReader
from engineering_influence.services.cancel_run import CancelRun
from engineering_influence.services.interfaces.cancel_run_interface import CancelRunInterface
from engineering_influence.services.interfaces.create_run_interface import CreateRunInterface
from engineering_influence.services.interfaces.export_run_interface import ExportRunInterface
from engineering_influence.services.interfaces.list_runs_interface import ListRunsInterface
from engineering_influence.services.interfaces.local_model_doctor_interface import (
    LocalModelDoctorInterface,
)
from engineering_influence.services.interfaces.model_doctor_interface import (
    ModelDoctorInterface,
)
from engineering_influence.services.interfaces.readiness_doctor_interface import (
    ReadinessDoctorInterface,
)
from engineering_influence.services.interfaces.resolve_spend_consent_interface import (
    ResolveSpendConsentInterface,
)
from engineering_influence.services.interfaces.resume_run_interface import ResumeRunInterface
from engineering_influence.services.interfaces.search_doctor_interface import (
    SearchDoctorInterface,
)
from engineering_influence.services.interfaces.spend_ceiling_interface import (
    SpendCeilingInterface,
)
from engineering_influence.services.local_default_model import LocalDefaultModel
from engineering_influence.services.local_model_doctor import LocalModelDoctor
from engineering_influence.services.mcp_client_factory import McpClientFactory
from engineering_influence.services.mcp_server_probe import McpServerProbe
from engineering_influence.services.model_doctor import ModelDoctor
from engineering_influence.services.plugin_folder_converter import PluginFolderConverter
from engineering_influence.services.plugin_importer import PluginImporter
from engineering_influence.services.plugin_installer import PluginInstaller
from engineering_influence.services.plugin_lock_verifier import PluginLockVerifier
from engineering_influence.services.plugin_marketplace import PluginMarketplace
from engineering_influence.services.readiness_doctor import ReadinessDoctor
from engineering_influence.services.resolve_spend_consent import ResolveSpendConsent
from engineering_influence.services.resume_run import ResumeRun
from engineering_influence.services.run_progress import RunProgress
from engineering_influence.services.screenplay_title_parser import ScreenplayTitleParser
from engineering_influence.services.search_doctor import SearchDoctor
from engineering_influence.services.skill_converter import SkillConverter
from engineering_influence.services.skill_importer import SkillImporter
from engineering_influence.services.skill_lock_editor import SkillLockEditor
from engineering_influence.services.skill_lock_verifier import SkillLockVerifier
from engineering_influence.services.skill_markdown_parser import SkillMarkdownParser
from engineering_influence.services.source_intake import SourceIntake
from engineering_influence.services.start_pipeline import StartPipeline
from engineering_influence.services.tool_lock_auditor import ToolLockAuditor
from engineering_influence.services.tool_lock_editor import ToolLockEditor
from engineering_influence.services.tool_lock_verifier import ToolLockVerifier
from engineering_influence.services.voice_eligibility import VoiceEligibility
from engineering_influence.services.voice_training_recipe import VoiceTrainingRecipe
from engineering_influence.services.voicebank_parser import VoicebankParser

if TYPE_CHECKING:
    import httpx

    from engineering_influence.controllers.publishing_controller import PublishingController


class CliRuntime(CliRuntimeInterface):
    """Wire ``ei``: a local pipeline planner, the book, server and database commands.

    ``probe_timeout_seconds`` bounds each request of ``doctor --probe``. ``publishing`` replaces the factory that wires the book commands to the real file system and
    toolchain, so a test can drive the whole command line over fakes. ``brave_base_url`` is where ``doctor --search`` finds Brave, so a test can point it at a local server.
    ``local_searxng_url`` is the SearXNG a run with the free local model falls back to when no search is configured; the
    doctor checks that same address, so it reports on the search a run would really use.
    """

    LOCAL_MODEL_WAIT_SECONDS = 300.0

    TOOL_SESSION_SECONDS = 120.0
    TOOL_REQUEST_SECONDS = 30.0
    TOOL_MEMORY_BYTES = 2 * 1024**3
    TOOL_DISK_BYTES = 1024**3
    PLUGIN_BUNDLE_BYTES = 512 * 1024

    def __init__(
        self,
        publishing: PublishingControllerFactoryInterface | None = None,
        queue: QueueInterface | None = None,
        probe_timeout_seconds: float = 10.0,
        bundles: BundleFetcherInterface | None = None,
        brave_base_url: str = "https://api.search.brave.com",
        local_searxng_url: str = "http://127.0.0.1:8888",
        sandbox: McpServerSandboxInterface | None = None,
    ) -> None:
        """Remember the publishing factory, queue, probe timeout and bundles the commands use."""
        self._sandbox = sandbox or McpServerSandbox(sys.platform, shutil.which, Path.home())
        self._publishing = publishing
        self._queue = queue
        self._probe_timeout_seconds = probe_timeout_seconds
        self._bundles = bundles
        self._brave_base_url = brave_base_url
        self._local_searxng_url = local_searxng_url

    def build(self) -> CliApplicationInterface:
        """Wire the controller, the book commands and the server commands."""
        controller = ProjectController(StartPipeline(InMemoryLedger(), InMemoryQueue()))
        return CliApplication(
            controller,
            BookCli(
                self._publishing_controller,
                self._local_book_creator,
                self._keep_awake(),
                self._read_sources,
                self._read_bible,
                self._read_title,
            ),
            ServeCli(ServeStarter()),
            DbCli(self._schema_migrator, self._secret_provider),
            RunCli(
                self._resume_run,
                self._cancel_run,
                self._run_status,
                self._export_run,
                self._create_run,
                self._list_runs,
                BriefReader(),
                self._resolve_spend,
            ),
            DoctorCli(
                self._model_doctor,
                self._search_doctor,
                self._local_model_doctor,
                os.environ,
                self._readiness_doctor,
            ),
            self._tools_cli(),
            self._skills_cli(),
            self._plugins_cli(),
            AcpCli(self._acp_application, sys.stdin, sys.stdout),
            EvaluateCli(self._release_evaluator, os.environ, __version__),
            self._voices_cli(),
        )

    @staticmethod
    def _voices_cli() -> VoicesCli:
        """Wire ``voices``: the catalog shipped with the package, any folders ``EI_VOICE_CATALOGS`` names, and the
        attestations in the file ``EI_VOICES_ATTESTATIONS`` names."""
        folders = tuple(
            Path(part)
            for part in os.environ.get("EI_VOICE_CATALOGS", "").split(os.pathsep)
            if part.strip()
        )
        named = os.environ.get("EI_VOICES_ATTESTATIONS", "").strip()
        bank = TomlVoiceBank(VoicebankParser(), folders, Path(named) if named else None)
        return VoicesCli(
            bank, VoiceEligibility(), date.today(), TomlTrainingCorpora(), VoiceTrainingRecipe()
        )

    def _skills_cli(self) -> SkillsCli:
        """Wire ``skills``: it reads and writes the lock and the skill files, and starts nothing."""
        files = DirectorySkillFiles()
        parser = TomlSkillParser()
        verifier = SkillLockVerifier(files, parser)
        importer = SkillImporter(
            FileSkillSource(),
            SkillMarkdownParser(),
            SkillConverter(),
            TomlSkillWriter(),
            NewFileSkillSink(),
            DirectorySkillFiles.MAX_BYTES,
        )
        return SkillsCli(
            SkillLockEditor(files, parser, verifier),
            verifier,
            TomlSkillLockStore(),
            os.environ,
            importer,
        )

    def _plugins_cli(self) -> PluginsCli:
        """Wire ``plugins``: it reads and writes locks and files, and starts and contacts nothing.

        A bundle may be up to 512 KiB (a skill file stays at 64 KiB), which holds the most skills and
        servers a plugin may name.
        """
        skill_files = DirectorySkillFiles()
        skill_parser = TomlSkillParser()
        skills = SkillLockEditor(
            skill_files, skill_parser, SkillLockVerifier(skill_files, skill_parser)
        )
        bundle_files = DirectorySkillFiles(self.PLUGIN_BUNDLE_BYTES)
        parser = TomlPluginParser(skill_parser)
        fetcher = self._bundles or LazyBundleFetcher(self._bundle_fetcher)
        return PluginsCli(
            PluginInstaller(bundle_files, parser, TomlSkillWriter(), skills),
            PluginImporter(
                DirectoryPluginFolderReader(FileSkillSource()),
                PluginFolderConverter(SkillMarkdownParser(), SkillConverter()),
                TomlPluginWriter(),
                parser,
                NewFileSkillSink(),
                self.PLUGIN_BUNDLE_BYTES,
            ),
            PluginLockVerifier(bundle_files, parser),
            PluginMarketplace(
                fetcher,
                bundle_files,
                TomlPluginIndexParser(),
                parser,
                JsonMarketplaceParser(),
                self.PLUGIN_BUNDLE_BYTES,
            ),
            TomlPluginLockStore(),
            TomlSkillLockStore(),
            os.environ,
        )

    def _bundle_fetcher(self) -> BundleFetcherInterface:
        """The downloader for an index or a plugin file; it needs ``httpx``, so it is built on first use only."""
        import httpx

        from engineering_influence.infrastructure.plugins.http_bundle_fetcher import (
            HttpBundleFetcher,
        )
        from engineering_influence.infrastructure.security.public_https_url_pinner import (
            PublicHttpsUrlPinner,
        )
        from engineering_influence.infrastructure.security.public_https_url_policy import (
            PublicHttpsUrlPolicy,
        )

        client = httpx.Client(timeout=httpx.Timeout(self.TOOL_REQUEST_SECONDS, connect=10.0))
        return HttpBundleFetcher(
            client, PublicHttpsUrlPinner(PublicHttpsUrlPolicy()), self.TOOL_REQUEST_SECONDS
        )

    def _tools_cli(self) -> ToolsCli:
        """Wire ``tools``: a server is started only by ``add`` and ``verify``, under these limits.

        The limits are for one look at a server: two minutes, 2 GiB of memory and 1 GiB of disk.
        """
        limits = ToolLimits(
            timeout_seconds=self.TOOL_SESSION_SECONDS,
            max_memory_bytes=self.TOOL_MEMORY_BYTES,
            max_disk_bytes=self.TOOL_DISK_BYTES,
        )
        hasher = Sha256FileHasher()
        probe = McpServerProbe(
            StdioMcpTransportFactory(limits, os.environ, self._sandbox),
            LazyRemoteTransportFactory(self._remote_transports),
            McpClientFactory("engineering-influence", __version__, self.TOOL_REQUEST_SECONDS),
            ToolLockVerifier(hasher),
        )
        return ToolsCli(
            ToolLockEditor(probe, hasher, PathExecutableFinder()),
            ToolLockAuditor(probe),
            TomlToolLockStore(),
            os.environ,
        )

    def _remote_transports(self) -> McpRemoteTransportFactoryInterface:
        """The transport for remote servers; it needs ``httpx``, so it is built on first use only."""
        from engineering_influence.infrastructure.security.public_https_url_pinner import (
            PublicHttpsUrlPinner,
        )
        from engineering_influence.infrastructure.security.public_https_url_policy import (
            PublicHttpsUrlPolicy,
        )
        from engineering_influence.infrastructure.tools.http_mcp_transport_factory import (
            HttpMcpTransportFactory,
        )

        return HttpMcpTransportFactory(
            self._tool_client,
            PublicHttpsUrlPinner(PublicHttpsUrlPolicy()),
            os.environ,
            self.TOOL_REQUEST_SECONDS,
            self.TOOL_SESSION_SECONDS,
        )

    def _tool_client(self) -> "httpx.Client":
        """A client for one look at a remote tool server; httpx is imported only when one is needed."""
        import httpx

        return httpx.Client(timeout=httpx.Timeout(self.TOOL_REQUEST_SECONDS, connect=10.0))

    def _search_doctor(self) -> SearchDoctorInterface:
        """Build the search doctor from the same settings the research stage reads, in the same order.

        ``EI_SEARXNG_URL`` first, then Brave when ``BRAVE_SEARCH_API_KEY`` is set. With neither, a run with the free
        local model (``EI_STAGE_EXECUTOR`` unset or ``local``) uses a SearXNG at its default address, so that is checked. The client is built here and lives until this one-shot
        command exits.
        """
        import httpx

        from engineering_influence.infrastructure.research.brave_search_provider import (
            BraveSearchProvider,
        )
        from engineering_influence.infrastructure.research.searxng_search_provider import (
            SearxngSearchProvider,
        )

        client = httpx.Client(timeout=self._probe_timeout_seconds)
        providers: list[tuple[str, SearchProviderInterface]] = []
        address = os.environ.get("EI_SEARXNG_URL", "").strip()
        if address:
            try:
                providers.append(("searxng", SearxngSearchProvider(client, address)))
            except ValueError as error:
                raise ApplicationError(
                    code="STAGE_SEARXNG_URL_INVALID",
                    message=f"EI_SEARXNG_URL is not usable: {error}",
                    http_status=503,
                ) from error
        try:
            key = self._secret_provider().require("BRAVE_SEARCH_API_KEY")
        except ApplicationError:
            key = ""
        if key:
            providers.append(("brave", BraveSearchProvider(client, key, self._brave_base_url)))
        if not providers and os.environ.get("EI_STAGE_EXECUTOR", "local") == "local":
            providers.append(
                (
                    "searxng at its default address",
                    SearxngSearchProvider(client, self._local_searxng_url),
                )
            )
        return SearchDoctor(tuple(providers))

    def _readiness_doctor(self) -> ReadinessDoctorInterface:
        """Build the readiness doctor over this interpreter's own modules, this ``PATH`` and the real profile reader."""
        from importlib.util import find_spec

        from engineering_influence.infrastructure.author.toml_author_profile_loader import (
            TomlAuthorProfileLoader,
        )
        from engineering_influence.infrastructure.tools.path_executable_finder import (
            PathExecutableFinder,
        )

        return ReadinessDoctor(
            lambda module: find_spec(module) is not None,
            PathExecutableFinder(),
            TomlAuthorProfileLoader(),
        )

    def _local_model_doctor(self) -> LocalModelDoctorInterface:
        """Build the local model doctor from the same settings the worker reads (``EI_LOCAL_MODEL``, ``EI_LOCAL_URL``).

        The completion's client waits up to ``LOCAL_MODEL_WAIT_SECONDS``, because the first call loads a model of
        about 13 GB into memory; the server probe's client uses the usual probe timeout.
        """
        import httpx

        from engineering_influence.infrastructure.models.http_ollama_server import HttpOllamaServer
        from engineering_influence.infrastructure.models.openai_compatible_model import (
            OpenAICompatibleModel,
        )

        free = LocalDefaultModel(os.environ)
        profile = free.profile()
        client = httpx.Client(
            timeout=httpx.Timeout(
                self.LOCAL_MODEL_WAIT_SECONDS, connect=self._probe_timeout_seconds
            )
        )
        model = OpenAICompatibleModel(
            client,
            "",
            free.descriptor(),
            profile.base_url,
            profile.output_cap_field,
            profile.reasoning_effort,
        )
        server = HttpOllamaServer(
            httpx.Client(timeout=self._probe_timeout_seconds), profile.base_url
        )
        return LocalModelDoctor(free, model, server)

    def _model_doctor(self, probe: bool) -> ModelDoctorInterface:
        """Build the model doctor; the probe, and the HTTP client behind it, only if asked for.

        The probe's client times out after ``probe_timeout_seconds`` (ten by default) and lives
        until this one-shot command exits.
        """
        from engineering_influence.infrastructure.models.toml_model_catalog_loader import (
            TomlModelCatalogLoader,
        )
        from engineering_influence.infrastructure.models.toml_model_profile_loader import (
            TomlModelProfileLoader,
        )

        model_probe: ModelProbeInterface | None = None
        if probe:
            import httpx

            from engineering_influence.infrastructure.models.http_model_probe import (
                HttpModelProbe,
            )

            model_probe = HttpModelProbe(httpx.Client(timeout=self._probe_timeout_seconds))
        return ModelDoctor(
            TomlModelCatalogLoader(),
            TomlModelProfileLoader(),
            self._secret_provider(),
            model_probe,
            date.today(),
        )

    def _run_repository(self) -> RunRepositoryInterface:
        """Open the stack's run repository, after checking its schema is current."""
        from engineering_influence.repositories.sqlmodel_run_repository import (
            SqlModelRunRepository,
        )

        url = self._secret_provider().require("EI_DATABASE_URL")
        self._schema_migrator().check(url)
        # A one-shot command keeps no pool, so no connection outlives it.
        return SqlModelRunRepository(url, pooled=False)

    def _broker_queue(self) -> QueueInterface:
        """The queue the worker reads, or the one a test injected."""
        if self._queue is not None:
            return self._queue
        import os

        from engineering_influence.infrastructure.rabbitmq_queue import RabbitMqQueueAdapter

        return RabbitMqQueueAdapter(
            self._secret_provider().require("EI_RABBITMQ_URL"),
            os.environ.get("EI_QUEUE_NAME", "engineering-influence.jobs"),
        )

    def _resume_run(self) -> ResumeRunInterface:
        """Build the resume service; it queues through the broker unless a queue was injected."""
        return ResumeRun(self._run_repository(), self._broker_queue())

    def _release_evaluator(
        self,
        work_dir: Path,
        rubric: Path,
        cases: Path,
        baseline: Path | None,
        settings: Mapping[str, str],
    ) -> ReleaseEvaluatorInterface:
        """Build the evaluation: the pipeline that makes the books and the judge that scores them; it needs the ``runtime`` extra."""
        from datetime import date

        from engineering_influence.runtime.evaluation_runtime import EvaluationRuntime

        return EvaluationRuntime(
            {**os.environ, **settings},
            self._secret_provider(),
            work_dir,
            rubric,
            cases,
            baseline,
            date.today(),
        )

    @staticmethod
    def _read_bible(folder: Path) -> tuple[BibleCard, ...]:
        """The bible folder's cards, checked as a whole before a run keeps them (ADR 0018)."""
        return BibleIntake(FilesystemBibleLibrary(), BibleCardParser()).intake(folder)

    @staticmethod
    def _read_title(folder: Path) -> str | None:
        """The folder's title.toml as text, checked against the title rules, or none when the folder has no such file."""
        path = folder / ScreenplayTitleParser.ARTIFACT
        if not path.is_file():
            return None
        text = path.read_text(encoding="utf-8")
        ScreenplayTitleParser().parse(text)
        return text

    @staticmethod
    def _read_sources(folder: Path) -> tuple[SourceEntry, ...]:
        """The source files in a folder, numbered and pinned, as a run keeps them."""
        return SourceIntake(FilesystemSourceLibrary()).intake(folder)

    @staticmethod
    def _keep_awake() -> SystemKeepAwake:
        """The sleep inhibitor for this machine; its warning goes to standard error."""
        return SystemKeepAwake.for_this_machine()

    def _local_book_creator(
        self, state_dir: Path, settings: Mapping[str, str]
    ) -> LocalBookCreatorInterface:
        """Build the one-process book maker over a state folder; it needs the ``runtime`` extra."""
        from engineering_influence.runtime.local_book_runtime import LocalBookRuntime

        return LocalBookRuntime(state_dir, {**os.environ, **settings}, self._secret_provider())

    def _spend_ceiling(self, runs: RunRepositoryInterface) -> SpendCeilingInterface:
        """The operator's spend ceilings (``EI_MAX_RUN_BUDGET_MICRO_USD``, ``EI_MAX_OUTSTANDING_BUDGET_MICRO_USD``)."""
        from engineering_influence.models.spend_limits import SpendLimits
        from engineering_influence.services.spend_ceiling import SpendCeiling

        return SpendCeiling(runs, SpendLimits.from_environment(os.environ))

    def _resolve_spend(self) -> ResolveSpendConsentInterface:
        runs = self._run_repository()
        return ResolveSpendConsent(runs, self._broker_queue(), self._spend_ceiling(runs))

    def _create_run(self) -> CreateRunInterface:
        """Build the create service: it saves the run and queues its first stage on the broker."""
        from engineering_influence.services.create_run import CreateRun

        runs = self._run_repository()
        return CreateRun(runs, self._broker_queue(), ceiling=self._spend_ceiling(runs))

    def _list_runs(self) -> ListRunsInterface:
        """Build the list service; it needs only the database."""
        from engineering_influence.services.list_runs import ListRuns

        return ListRuns(self._run_repository())

    def _run_status(self) -> RunControllerInterface:
        """Build the read controller; it needs only the database."""
        from engineering_influence.controllers.run_controller import RunController
        from engineering_influence.repositories.sqlmodel_artifact_store import (
            SqlModelArtifactStore,
        )
        from engineering_influence.repositories.sqlmodel_run_repository import (
            SqlModelRunRepository,
        )
        from engineering_influence.services.read_run import ReadRun

        url = self._secret_provider().require("EI_DATABASE_URL")
        self._schema_migrator().check(url)
        return RunController(
            ReadRun(
                SqlModelRunRepository(url, pooled=False),
                SqlModelArtifactStore(url, pooled=False),
            )
        )

    def _export_run(self) -> ExportRunInterface:
        """Build the export service; it reads the database and writes the folder it is given."""
        from engineering_influence.infrastructure.export.directory_project_files_writer import (
            DirectoryProjectFilesWriter,
        )
        from engineering_influence.repositories.sqlmodel_artifact_store import (
            SqlModelArtifactStore,
        )
        from engineering_influence.repositories.sqlmodel_run_repository import (
            SqlModelRunRepository,
        )
        from engineering_influence.services.export_run import ExportRun
        from engineering_influence.services.read_run import ReadRun

        url = self._secret_provider().require("EI_DATABASE_URL")
        self._schema_migrator().check(url)
        return ExportRun(
            ReadRun(
                SqlModelRunRepository(url, pooled=False),
                SqlModelArtifactStore(url, pooled=False),
            ),
            DirectoryProjectFilesWriter(),
        )

    def _acp_application(self) -> AcpApplicationInterface:
        """Build the Agent Client Protocol application over the same services ``ei run`` uses."""
        from engineering_influence.interactions.acp.application import AcpApplication
        from engineering_influence.repositories.sqlmodel_acp_session_store import (
            SqlModelAcpSessionStore,
        )
        from engineering_influence.services.create_run import CreateRun

        runs = self._run_repository()
        return AcpApplication(
            CreateRun(runs, self._broker_queue(), ceiling=self._spend_ceiling(runs)),
            CancelRun(runs),
            BriefReader(),
            RunProgress(runs),
            ResolveSpendConsent(runs, self._broker_queue(), self._spend_ceiling(runs)),
            SqlModelAcpSessionStore(
                self._secret_provider().require("EI_DATABASE_URL"), pooled=False
            ),
            locks=self._session_lock,
        )

    @staticmethod
    def _session_lock(cwd: str) -> ToolLock:
        """The operator's lock for a session: EI_TOOL_LOCK, else ei-tools.lock.toml in the session's folder, the file the
        ``tools`` command reads. With no lock, the session can select no server."""
        configured = os.environ.get("EI_TOOL_LOCK", "").strip()
        path = Path(configured) if configured else Path(cwd) / "ei-tools.lock.toml"
        return TomlToolLockStore().load(path) or ToolLock()

    def _cancel_run(self) -> CancelRunInterface:
        """Build the cancel service; it needs only the database."""
        return CancelRun(self._run_repository())

    def _secret_provider(self) -> SecretProviderInterface:
        """Build the secret provider on first use; it needs the ``runtime`` extra."""
        from engineering_influence.infrastructure.security.env_secret_provider import (
            EnvSecretProvider,
        )

        return EnvSecretProvider()

    def _schema_migrator(self) -> SchemaMigratorInterface:
        """Build the migrator on first use; it needs the ``runtime`` extra."""
        from engineering_influence.infrastructure.schema_migrator import SchemaMigrator

        return SchemaMigrator()

    def _publishing_controller(self, root: Path) -> "PublishingController":
        """Build the publishing controller on first use.

        The real factory imports Pillow, numpy and the PDF libraries, so it is imported only when
        a book command runs; the rest of ``ei`` keeps working without the ``publishing`` extra.
        """
        factory = self._publishing
        if factory is None:
            from engineering_influence.runtime.publishing_controller_factory import (
                PublishingControllerFactory,
            )

            factory = PublishingControllerFactory()
        return factory.create(root)
