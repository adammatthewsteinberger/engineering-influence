# Made with ❤️ by [Vibey](https://the-vibey-project.github.io/vibey/), Developed by [Adam Matthew Steinberger](https://vibewithadam.matthewsteinberger.com/) ([@adammatthewsteinberger](https://github.com/adammatthewsteinberger/)).
"""ProcessMeter: reads real processes and real directories."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from engineering_influence.infrastructure.process.process_meter import ProcessMeter

MIB = 2**20

# The holders keep their memory small and random. Pages of one repeated byte compress to almost
# nothing, and under memory pressure macOS moves them into its compressor, where ps no longer
# counts them as resident: a busy machine measured 327 MiB for a group holding 600 MiB. Random
# pages can still be swapped out, so each holder asks for tens of MiB, not hundreds, and the
# bounds leave room for some of it to be paged out. The holders never touch their memory again
# once it is filled: a holder that keeps reading it pulls swapped pages back in, in bursts, and its
# resident size then jumps up and back within milliseconds, faster than two readings can catch.


def resident_bytes(group: int) -> int:
    """What ps says the group has in RAM right now: the test's own reading, not the meter's."""
    listing = subprocess.run(
        ["ps", "-axo", "pgid=,rss="], capture_output=True, text=True, check=True
    ).stdout
    rows = (line.split() for line in listing.splitlines())
    return sum(int(rss) for pgid, rss in rows if int(pgid) == group) * 1024


def meter_reading(group: int, held: int, floor: int) -> int:
    """The meter's reading of the group; a skip when it is under the floor because of paging.

    Resident size is what the OS keeps in RAM, not what a process owns. With swap nearly full (a
    large local model loaded, say), even a small, busy holder is paged out, and no meter can measure
    memory that is not there. So a low reading is excused only when the test's own reading, taken
    just before and just after, shows the group held less than ``held`` in RAM; a high one never is.

    A holder that does not touch its memory can only lose pages to paging, never win them back, so
    its resident size only falls: the meter's reading must lie between the test's own reading just
    after and just before it. A meter that counts a process twice, or leaves one out, fails here
    even when so much is paged out that the fixed bounds could not tell.
    """
    before = resident_bytes(group)
    measured = ProcessMeter().memory_bytes(group)
    resident = resident_bytes(group)
    assert 0.9 * resident <= measured <= 1.1 * before, "the meter disagrees with ps about the group"
    if measured <= floor and resident < held:
        pytest.skip(
            f"this machine is too short of memory to measure resident size: the test holds "
            f"{held // MIB} MiB but as little as {resident // MIB} MiB of the group was in RAM"
        )
    return measured


def holder(megabytes: int) -> subprocess.Popen[str]:
    """A child in its own group that holds the memory and then sleeps."""
    code = (
        f"import os, time; data = os.urandom({megabytes} * 1024 * 1024); "
        "print('up', flush=True); time.sleep(3600)"
    )
    process = subprocess.Popen(
        [sys.executable, "-c", code], stdout=subprocess.PIPE, text=True, start_new_session=True
    )
    assert process.stdout is not None and process.stdout.readline() == "up\n"
    return process


def test_memory_is_the_resident_size_of_the_whole_group() -> None:
    process = holder(64)
    try:
        measured = meter_reading(process.pid, held=64 * MIB, floor=40 * MIB)
        assert 40 * MIB < measured < 150 * MIB  # one Python with 64 MiB; not two, not a bare one
    finally:
        process.kill()
        process.wait()
        if process.stdout:
            process.stdout.close()


def test_memory_of_a_group_that_is_gone_is_zero() -> None:
    finished = subprocess.Popen([sys.executable, "-c", "pass"], start_new_session=True)
    finished.wait()
    assert ProcessMeter().memory_bytes(finished.pid) == 0


def test_memory_counts_only_the_named_group() -> None:
    process = holder(64)
    try:
        assert ProcessMeter().memory_bytes(process.pid + 7919) == 0
    finally:
        process.kill()
        process.wait()
        if process.stdout:
            process.stdout.close()


def test_disk_is_the_total_size_of_the_files_below_the_directory(tmp_path: Path) -> None:
    (tmp_path / "a.bin").write_bytes(b"x" * 1000)
    (tmp_path / "deep" / "er").mkdir(parents=True)
    (tmp_path / "deep" / "b.bin").write_bytes(b"x" * 250)
    (tmp_path / "deep" / "er" / "c.bin").write_bytes(b"x" * 25)
    assert ProcessMeter().disk_bytes(tmp_path) == 1275


def test_disk_does_not_follow_symbolic_links(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "huge.bin").write_bytes(b"x" * MIB)
    inside = tmp_path / "inside"
    inside.mkdir()
    (inside / "file.bin").write_bytes(b"x" * 10)
    (inside / "file-link").symlink_to(outside / "huge.bin")
    (inside / "dir-link").symlink_to(outside, target_is_directory=True)
    link_size = os.lstat(inside / "file-link").st_size
    assert ProcessMeter().disk_bytes(inside) == 10 + link_size < MIB


def test_disk_of_a_directory_that_does_not_exist_is_zero(tmp_path: Path) -> None:
    assert ProcessMeter().disk_bytes(tmp_path / "absent") == 0


@pytest.mark.skipif(os.geteuid() == 0, reason="root can read anything")
def test_an_entry_that_cannot_be_read_counts_as_nothing(tmp_path: Path) -> None:
    locked = tmp_path / "locked"
    locked.mkdir()
    (locked / "f.bin").write_bytes(b"x" * 10)
    locked.chmod(0o444)  # the names can be listed, but the entries cannot be examined
    try:
        assert ProcessMeter().disk_bytes(locked) == 0
    finally:
        locked.chmod(0o755)


TWO_HOLDERS = """
import os, subprocess, sys, time
from pathlib import Path
ready = Path(sys.argv[1])
child = "import os, sys, time; from pathlib import Path; d = os.urandom(64 * 1024 * 1024); Path(sys.argv[1]).write_text('x'); time.sleep(3600)"
subprocess.Popen([sys.executable, "-c", child, str(ready)])
data = os.urandom(64 * 1024 * 1024)
while not ready.exists(): time.sleep(0.05)
print("up", flush=True)
time.sleep(3600)
"""


def test_memory_is_summed_over_every_process_in_the_group(tmp_path: Path) -> None:
    process = subprocess.Popen(
        [sys.executable, "-c", TWO_HOLDERS, str(tmp_path / "ready")],
        stdout=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        assert process.stdout is not None and process.stdout.readline() == "up\n"
        measured = meter_reading(process.pid, held=128 * MIB, floor=120 * MIB)
        # One holder is about 82 MiB with Python itself, both about 164 MiB.
        assert measured > 120 * MIB
    finally:
        os.killpg(process.pid, 9)
        process.wait()
        if process.stdout:
            process.stdout.close()


def test_ps_is_run_from_where_the_system_keeps_it_not_looked_up_on_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    process = holder(16)
    try:
        monkeypatch.setenv("PATH", str(tmp_path))  # a folder with no ps in it

        assert ProcessMeter().memory_bytes(os.getpgid(process.pid)) > 0  # ps ran and found it
    finally:
        process.kill()
        process.wait()


def test_the_first_place_that_has_ps_is_the_one_used() -> None:
    seen: list[str] = []

    def only_the_second(place: str) -> bool:
        seen.append(place)
        return place == "/usr/bin/ps"

    assert ProcessMeter(only_the_second)._ps() == "/usr/bin/ps"
    assert seen == ["/bin/ps", "/usr/bin/ps"]
    assert ProcessMeter(lambda place: True)._ps() == "/bin/ps"


def test_with_ps_in_neither_place_the_search_path_is_the_fallback() -> None:
    assert ProcessMeter(lambda place: False)._ps() == "ps"


def test_without_ps_anywhere_the_meter_says_what_to_install_rather_than_crashing() -> None:
    from engineering_influence.errors.typesetting.book_build_error import BookBuildError

    # No ps at either location, and none to find on PATH under the bare name.
    meter = ProcessMeter(exists=lambda place: False, fallback="/no/such/ps")

    with pytest.raises(BookBuildError, match="install the procps package"):
        meter.memory_bytes(os.getpid())


def test_a_ps_that_fails_is_an_error_and_not_a_silent_zero(tmp_path: Path) -> None:
    """If ps runs and fails, the meter must raise: a zero would tell the runner a tool uses no memory."""
    import subprocess as sub

    failing = tmp_path / "ps"
    failing.write_text("#!/bin/sh\necho 'boom' >&2\nexit 1\n")
    failing.chmod(0o755)
    meter = ProcessMeter(exists=lambda place: place == str(failing), fallback=str(failing))

    with pytest.raises(sub.CalledProcessError):
        meter.memory_bytes(os.getpid())
