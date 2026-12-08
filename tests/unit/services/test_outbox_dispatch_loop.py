# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).

"""OutboxDispatchLoop: dispatches on its interval, survives a failed pass, stops when asked, and keeps the secret out of
its logs."""

import asyncio
import logging

import pytest

from engineering_influence.services.interfaces.dispatch_outbox_interface import (
    DispatchOutboxInterface,
)
from engineering_influence.services.outbox_dispatch_loop import OutboxDispatchLoop

PATIENCE_SECONDS = 10.0


class Recording(DispatchOutboxInterface):
    """Counts the passes, fails the first fail_first of them, and says when it has seen enough."""

    def __init__(self, fail_first: int = 0, enough: int = 2) -> None:
        self.passes: list[bytes] = []
        self.seen_enough = asyncio.Event()
        self._fail_first = fail_first
        self._enough = enough

    async def dispatch(self, secret: bytes) -> int:
        self.passes.append(secret)
        if len(self.passes) >= self._enough:
            self.seen_enough.set()
        if len(self.passes) <= self._fail_first:
            raise RuntimeError("the receiver is down")
        return 0


async def run_until_enough(dispatch: Recording, secret: bytes = b"k") -> None:
    """Run the loop until the dispatcher has seen enough passes, then stop it.

    Waiting for the passes, not for a fixed time, keeps a slow machine from failing the test; a loop
    that never gets there still fails it, after PATIENCE_SECONDS.
    """
    stop = asyncio.Event()
    task = asyncio.create_task(OutboxDispatchLoop(dispatch, secret, 0.01).run(stop))
    try:
        await asyncio.wait_for(dispatch.seen_enough.wait(), timeout=PATIENCE_SECONDS)
    finally:
        stop.set()
        await task


def test_passes_repeat_until_the_stop_signal() -> None:
    dispatch = Recording()
    asyncio.run(run_until_enough(dispatch))
    assert len(dispatch.passes) >= 2


def test_a_failed_pass_is_logged_and_the_next_one_still_runs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    dispatch = Recording(fail_first=1)
    with caplog.at_level(logging.ERROR):
        asyncio.run(run_until_enough(dispatch))
    assert len(dispatch.passes) >= 2
    assert "webhook dispatch pass failed" in caplog.text


def test_the_secret_is_never_logged(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG):
        asyncio.run(run_until_enough(Recording(fail_first=1), b"topsecret-value"))
    assert "webhook dispatch pass failed" in caplog.text  # the failed pass was logged
    assert "topsecret-value" not in caplog.text


def test_an_interval_below_the_minimum_is_refused() -> None:
    with pytest.raises(ValueError, match="at least 0.01"):
        OutboxDispatchLoop(Recording(), b"k", 0.0)
