# engineering-influence-sdk

**BLUF:** A small typed Python client for the REST API of a running engineering-influence stack: start a book
run, watch it, answer its request for more budget, and download what it made. Sync and async, same methods.
To write one book on your own machine you do not need this; use the `ei book create` command.

[engineering-influence](https://github.com/adammatthewsteinberger/engineering-influence) turns an idea into a
finished work with nobody in the loop: a KDP-ready book (non-fiction or a novel, with an audiobook), a screenplay, or
an album with sheet music and a release package. This client starts and follows runs on a stack you run yourself.
**An album cannot be started through the API or this client:** the stack refuses an album brief with
`RUN_KIND_UNSUPPORTED`, and only the `ei book create` command can start one.

```python
from engineering_influence_sdk import EngineeringInfluenceClient

client = EngineeringInfluenceClient("http://127.0.0.1:8000", api_key="...")
run = client.create_run(
    {
        "schema_version": 1,
        "kind": "nonfiction",
        "idea": "Windowsill herbs",
        "budget_micro_usd": 5000000,
    }
)
status = client.get_run(run["run_id"])  # status, stage, budget and the names of its artifacts
pdf = client.get_artifact(run["run_id"], "book/my-book.pdf")  # bytes, once the run has built it
client.close()
```

The client also has `list_runs`, `resume_run`, `cancel_run`, `grant_run` and `deny_run` (answer a run's request for
more budget), and `start_pipeline` (the older, experimental stage pipeline). `AsyncEngineeringInfluenceClient` has
the same methods, awaited. The key is sent as `Authorization: Bearer <key>`. Any answer that is not 2xx raises
`httpx.HTTPStatusError`.

Requires Python 3.12 or newer. Licensed under MIT.
