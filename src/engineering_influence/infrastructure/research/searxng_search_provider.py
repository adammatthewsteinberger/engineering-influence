# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""Web search through a SearXNG instance, over plain httpx."""

from typing import Any
from urllib.parse import urlsplit

import httpx

from engineering_influence.errors.application_error import ApplicationError
from engineering_influence.errors.transient_stage_error import TransientStageError
from engineering_influence.infrastructure.research.search_results import SearchResults
from engineering_influence.interfaces.search_provider_interface import SearchProviderInterface
from engineering_influence.models.search_hit import SearchHit


class SearxngSearchProvider(SearchProviderInterface):
    """``GET /search?q=...&format=json`` against a SearXNG instance you run or trust.

    Written from SearXNG's documented request and response shape, tested against a local server
    that follows it, and checked against the pinned image in ``examples/searxng``. The instance must
    list ``json`` under ``search.formats`` in its ``settings.yml``, or it answers 403. SearXNG takes
    no result count, so the list is cut here. Only each result's link and title are kept. The
    adapter never retries: the exception type is the contract (as in ADR 0007). A timeout, a 429
    (its rate limiter) or a 5xx is a TransientStageError, and any other refusal is an
    ApplicationError. So is a 200 with no results when SearXNG lists engines that did not answer
    (``unresponsive_engines``): that is an outage, often a machine too busy for the engines to reply
    in time, not a search that found nothing. There is no key and no plan, so nothing here is a
    capacity failure. The query goes to the instance, which sends it on to the search engines it is
    set to use.
    """

    MAX_QUERY_CHARACTERS = 400
    MAX_COUNT = 20
    SHOWN_ENGINES = 5
    SHOWN_CHARACTERS = 40

    def __init__(self, client: httpx.Client, base_url: str) -> None:
        """Remember the HTTP client and the SearXNG address."""
        parts = urlsplit(base_url.strip())
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError("a SearXNG address is an http or https URL with a host")
        if parts.username is not None or parts.query or parts.fragment:
            raise ValueError("a SearXNG address has no credentials, query or fragment")
        self._client = client
        self._base_url = base_url.strip().rstrip("/")

    def search(self, query: str, count: int) -> tuple[SearchHit, ...]:
        """Up to ``count`` distinct links for the query, best first, or none."""
        text = SearchResults.check_query(query, count, self.MAX_QUERY_CHARACTERS, self.MAX_COUNT)
        try:
            response = self._client.get(
                f"{self._base_url}/search",
                params={"q": text, "format": "json"},
                headers={"accept": "application/json"},
            )
        except httpx.TransportError as error:
            raise TransientStageError(
                f"SearXNG could not be reached: {type(error).__name__}"
            ) from error
        status = response.status_code
        if status == 429 or status >= 500:
            raise TransientStageError(f"SearXNG answered {status}")
        if status == 403:
            raise self._error(
                "SEARCH_REJECTED",
                "SearXNG refused the request (403); is json listed under search.formats "
                "in its settings.yml?",
            )
        if status != 200:
            raise self._error("SEARCH_REJECTED", f"SearXNG rejected the request ({status})")
        return self._hits(response, count)

    def _hits(self, response: httpx.Response, count: int) -> tuple[SearchHit, ...]:
        try:
            data: Any = response.json()
        except ValueError as error:
            raise self._unexpected() from error
        if not isinstance(data, dict) or not isinstance(data.get("results", []), list):
            raise self._unexpected()
        hits = SearchResults.hits(data.get("results", []), count)
        silent = data.get("unresponsive_engines")
        if not hits and isinstance(silent, list) and silent:
            raise TransientStageError(self._no_answer(silent))
        return hits

    def _no_answer(self, silent: list[Any]) -> str:
        """Why there are no links: which engines did not answer, cleaned, since the names come from a reply."""
        named: list[str] = []
        for entry in silent:
            if not isinstance(entry, list) or not entry or not isinstance(entry[0], str):
                continue
            parts = [self._clean(part) for part in entry[:2] if isinstance(part, str)]
            label = ": ".join(part for part in parts if part)
            if label and label not in named:
                named.append(label)
        listed = f" ({', '.join(named[: self.SHOWN_ENGINES])})" if named else ""
        return (
            f"no engine answered SearXNG in time{listed}; "
            "the machine may be short of memory or CPU, or the engines may be blocking it"
        )

    def _clean(self, text: str) -> str:
        """Plain ASCII letters, digits, spaces, dots, dashes and underscores, cut; nothing that could steer a terminal."""
        kept = "".join(c for c in text if c.isascii() and (c.isalnum() or c in " ._-"))
        return " ".join(kept.split())[: self.SHOWN_CHARACTERS]

    def _unexpected(self) -> ApplicationError:
        return self._error(
            "SEARCH_UNEXPECTED_REPLY",
            "SearXNG sent a reply in a shape this adapter does not know",
        )

    @staticmethod
    def _error(code: str, message: str) -> ApplicationError:
        return SearchResults.error(code, message)
