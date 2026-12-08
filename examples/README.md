# Examples

**BLUF:** Every example here is the real thing, not a mock: real shell commands, real HTTP requests, a real MCP
client, a real webhook server. The test suite runs every script, so a command you copy from this page works.
Most need the stack; `sh examples/up.sh` starts one with generated credentials. To write a book you need none
of this: see [Getting started](../docs/GETTING_STARTED.md).

> **Daniel:** Every project has an examples folder. In my experience half of them stopped working two releases
> ago and nobody noticed.
>
> **Professor Feynman:** Why did nobody notice?
>
> **Daniel:** Because nothing ran them. They are photographs of code that worked once.
>
> **Professor Feynman:** So what would make an example a window instead of a photograph?
>
> **Daniel:** If the build ran it. If it broke, the build would break.
>
> **Professor Feynman:** That is the rule here: `tests/e2e/test_examples.py` runs each script and checks what it
> prints. One caution. They prove the plumbing: a request goes in, a job comes out, a signature verifies. The
> example worker writes placeholder text, so they do not show you a book.
>
> **Daniel:** Plumbing here, books in Getting started. I will keep the two apart.

Each example does what you would do for real: shell commands for the CLI, `requests` and
`curl` for HTTP, the SDK for Python, a real MCP client for MCP, and a real HTTP server for
webhooks. The test suite runs every script (`tests/e2e/test_examples.py`), and
`compose_smoke.sh` runs the curl example against the full stack. `searxng/`, the author profile and the
Claude Code skill are files to copy, not scripts, so no test runs them.

```text
examples/
├── up.sh · down.sh            start / stop the stack with generated credentials
├── .env.example               a template for `examples/.env`, to fill in by hand instead of running `up.sh`
├── docker-compose.yml         Postgres, RabbitMQ, a one-shot migrate step, API, worker (no default credentials)
├── docker-compose.tex.yml     an override whose worker has the TeX tools, so `build` can make the book
├── compose_smoke.sh           end-to-end check used by CI
├── sample_project/            the project every example sends
├── cli/run.sh                 the `ei` command in a terminal
├── api/start_pipeline.py      REST with Python `requests`
├── api/run.sh                 REST with curl
├── sdk/sync_client.py         Python SDK, synchronous
├── sdk/async_client.py        Python SDK, asynchronous (three pipelines at once)
├── mcp/server.py              the MCP server over stdio
├── mcp/client.py              an MCP client that spawns it and calls the tool
├── webhooks/receiver.py       a stdlib receiver that verifies signature, time and replay
├── webhooks/send_event.py     sends valid, replayed, tampered and stale deliveries
├── observability/scrape.py    health, correlation id, Prometheus metrics
├── searxng/                   a local web search for the research stage
├── author-profile.example.toml  a starter author profile (copy it, change every value)
└── claude-code/               the skill that lets Claude Code write a book with `ei`
```

## Run against the stack

```bash
sh examples/up.sh                    # creates examples/.env on first run
set -a; . examples/.env; set +a      # EI_BASE_URL, EI_API_KEY, EI_WEBHOOK_SECRET
```

| Example | Command | Needs |
|---|---|---|
| REST (`requests`) | `uv run examples/api/start_pipeline.py` | `EI_API_KEY` |
| REST (curl) | `sh examples/api/run.sh` | `EI_API_KEY`, `curl` |
| SDK sync / async | `uv run python examples/sdk/sync_client.py` (or `async_client.py`) | `EI_API_KEY`, `uv sync --extra test` |
| Observability | `uv run examples/observability/scrape.py` | `EI_API_KEY` |
| MCP | `uv run python examples/mcp/client.py` | `uv sync --extra test` (no stack) |
| CLI | `EI="uv run ei" sh examples/cli/run.sh` | `uv sync --extra runtime --extra api --extra publishing` (no stack) |

The three scripts that import nothing from this package (`api/start_pipeline.py`,
`webhooks/send_event.py`, `observability/scrape.py`) declare their one dependency inline
([PEP 723](https://peps.python.org/pep-0723/)), so `uv run <script>` works from anywhere.

Variables: `EI_BASE_URL` (default `http://127.0.0.1:8000`), `EI_API_KEY`, `EI_WEBHOOK_SECRET`,
`EI_RECEIVER_PORT` (default `9000`), `EI_RECEIVER_URL`. A script that needs a credential and
does not find it exits with status 2 and says which variable.

## Webhooks

Two terminals, same secret:

```bash
# terminal 1
set -a; . examples/.env; set +a
python3 examples/webhooks/receiver.py
# terminal 2
set -a; . examples/.env; set +a
uv run examples/webhooks/send_event.py
```

```text
first delivery: 202 accepted
replay of the same delivery: 409 replayed
tampered body: 401 bad_signature
an hour old: 401 stale_timestamp
```

The worker sends these for the runs it advances ([WEBHOOKS.md](../docs/WEBHOOKS.md)); a run made with
`ei book create` sends none. The sender reproduces the worker's request, so you can build and test a receiver
without a stack. The signature format is in
[docs/INTERACTIONS.md](../docs/INTERACTIONS.md#webhooks).

## What these do not cover

`ei pipeline start` and the example MCP server (`examples/mcp/server.py`) use in-memory adapters: they validate and
plan, but they do not queue work on the stack. To run work on the stack, use REST, the SDK or `ei serve mcp`.

## Stop

```bash
sh examples/down.sh --volumes
```
