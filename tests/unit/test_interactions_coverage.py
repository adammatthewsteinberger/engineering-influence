# Made with ❤️ by Vibey.

"""The reference in docs/ names what the code serves: every REST route, every stage a run can take, every contract,
and every error code with the HTTP status it carries."""

import ast
import re
from pathlib import Path
from typing import Any

from error_code_reader import error_statuses
from fastapi.routing import APIRoute

from engineering_influence.controllers.project_controller import ProjectController
from engineering_influence.controllers.run_controller import RunController
from engineering_influence.infrastructure.in_memory_artifact_store import InMemoryArtifactStore
from engineering_influence.infrastructure.in_memory_ledger import InMemoryLedger
from engineering_influence.infrastructure.in_memory_queue import InMemoryQueue
from engineering_influence.infrastructure.in_memory_run_repository import InMemoryRunRepository
from engineering_influence.infrastructure.observability.bootstrap_metrics import BootstrapMetrics
from engineering_influence.infrastructure.observability.context_var_correlation import (
    ContextVarCorrelation,
)
from engineering_influence.infrastructure.security.constant_time_api_key_verifier import (
    ConstantTimeApiKeyVerifier,
)
from engineering_influence.infrastructure.security.token_bucket_rate_limiter import (
    TokenBucketRateLimiter,
)
from engineering_influence.interactions.api.api_guard import ApiGuard
from engineering_influence.interactions.api.api_observability import ApiObservability
from engineering_influence.interactions.api.application import ApiApplication
from engineering_influence.services.cancel_run import CancelRun
from engineering_influence.services.create_run import CreateRun
from engineering_influence.services.list_runs import ListRuns
from engineering_influence.services.read_run import ReadRun
from engineering_influence.services.readiness_probe import ReadinessProbe
from engineering_influence.services.resolve_spend_consent import ResolveSpendConsent
from engineering_influence.services.resume_run import ResumeRun
from engineering_influence.services.run_management import RunManagement
from engineering_influence.services.start_pipeline import StartPipeline

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "src" / "engineering_influence"
FASTAPI_OWN_ROUTES = {"openapi", "swagger_ui_html", "swagger_ui_redirect", "redoc_html"}
ERROR_ROW = re.compile(r"^\| `([A-Z0-9_]+)` \| ([0-9, ]+) \|$", re.MULTILINE)
Modules = dict[Path, tuple[ast.Module, dict[ast.AST, ast.AST]]]


def docs_text() -> str:
    return "\n".join(
        page.read_text(encoding="utf-8") for page in sorted((ROOT / "docs").glob("*.md"))
    )


def full_app() -> Any:
    """The REST application with every optional part wired in, so every route it can serve is registered."""
    runs, artifacts = InMemoryRunRepository(), InMemoryArtifactStore()
    queue = InMemoryQueue()
    guard = ApiGuard(
        ConstantTimeApiKeyVerifier(["k" * 24]), TokenBucketRateLimiter(burst=10, per_second=10)
    )
    observability = ApiObservability(
        ReadinessProbe(()), BootstrapMetrics(), ContextVarCorrelation()
    )
    return ApiApplication(
        ProjectController(StartPipeline(InMemoryLedger(), InMemoryQueue())),
        guard,
        observability=observability,
        runs=RunController(ReadRun(runs, artifacts)),
        creator=CreateRun(InMemoryRunRepository(), InMemoryQueue(), new_id=lambda: "run"),
        manager=RunManagement(
            ListRuns(runs),
            ResumeRun(runs, queue),
            CancelRun(runs),
            ResolveSpendConsent(runs, queue),
        ),
    ).build()


def served_routes(app: Any) -> set[tuple[str, str]]:
    """Each (method, path) the application serves, with FastAPI's own schema and docs pages left out."""
    found: set[tuple[str, str]] = set()
    for route in app.routes:
        if isinstance(route, APIRoute) and route.name not in FASTAPI_OWN_ROUTES:
            path = route.path.replace(":path}", "}")
            found |= {(method, path) for method in route.methods}
    return found


def test_every_rest_route_is_listed_in_interactions() -> None:
    text = (ROOT / "docs" / "INTERACTIONS.md").read_text(encoding="utf-8")
    missing = sorted(
        f"{method} {path}"
        for method, path in served_routes(full_app())
        if f"`{method} {path}`" not in text
    )
    assert missing == [], f"docs/INTERACTIONS.md does not list these routes: {missing}"


def test_every_stage_a_run_can_take_is_documented() -> None:
    stages = {stage for plan in CreateRun.PLANS.values() for stage in plan.stages}
    text = docs_text()
    missing = sorted(stage for stage in stages if f"`{stage}`" not in text)
    assert missing == [], f"no docs page names these stages: {missing}"


def test_every_contract_class_is_documented() -> None:
    names: set[str] = set()
    for path in (SOURCE / "contracts").rglob("*.py"):
        if "interfaces" in path.parts:
            continue
        names |= {
            node.name
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
            if isinstance(node, ast.ClassDef)
        }
    text = docs_text()
    missing = sorted(name for name in names if name not in text)
    assert missing == [], f"no docs page names these contracts: {missing}"


# ------------------------------------------------------------------------------ error codes and their statuses
def documented_error_statuses() -> dict[str, set[int]]:
    text = (ROOT / "docs" / "INTERACTIONS.md").read_text(encoding="utf-8")
    section = text.split("## Error codes\n", 1)[1].split("## REST API\n", 1)[0]
    return {
        code: {int(s) for s in statuses.split(", ")}
        for code, statuses in ERROR_ROW.findall(section)
    }


def test_every_error_raise_in_the_source_has_a_code_and_status_the_test_can_read() -> None:
    _, unresolved = error_statuses()
    assert unresolved == [], (
        f"the code or status of these raises is not readable from the source: {unresolved}"
    )


def test_the_error_code_table_lists_exactly_the_codes_and_statuses_the_source_raises() -> None:
    found, unresolved = error_statuses()
    assert unresolved == []
    documented = documented_error_statuses()
    only_docs = sorted(set(documented) - set(found))
    only_source = sorted(set(found) - set(documented))
    differs = sorted(
        code for code in set(found) & set(documented) if found[code] != documented[code]
    )
    assert not (only_docs or only_source or differs), (
        f"only in docs: {only_docs}; only in source: {only_source}; statuses differ: {differs}"
    )
