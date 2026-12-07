"""The packages the Dockerfile installs are the ones the worker image page says it installs."""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DOCKERFILE = (ROOT / "Dockerfile").read_text(encoding="utf-8")
PAGE = (ROOT / "docs" / "WORKER_IMAGE.md").read_text(encoding="utf-8")
CI_TOOLCHAIN = {
    "latexmk",
    "texlive-luatex",
    "texlive-latex-recommended",
    "texlive-latex-extra",
    "texlive-pictures",
    "texlive-fonts-recommended",
    "fonts-texgyre",
    "texlive-plain-generic",
    "texlive-extra-utils",
    "epubcheck",
    "default-jre-headless",
    "poppler-utils",
}


def stage(name: str) -> str:
    """The text of one stage of the Dockerfile: the runtime stage is the last, unnamed one."""
    stages = re.split(r"^FROM [^\n]+$", DOCKERFILE, flags=re.MULTILINE)
    headers = re.findall(r"^FROM ([^\n]+)$", DOCKERFILE, flags=re.MULTILINE)
    for header, body in zip(headers, stages[1:], strict=True):
        if (" AS " not in header and name == "runtime") or header.endswith(f" AS {name}"):
            return body
    raise AssertionError(f"no {name} stage in the Dockerfile")


def apt_packages(body: str) -> set[str]:
    """The packages of the apt-get install command in a stage, which runs until the next ``&&`` that is not a package."""
    start = body.index("apt-get install")
    command = body[start:]
    command = command.split("rm -rf", 1)[0]
    words = command.replace("\\", " ").split()
    return {
        word
        for word in words
        if re.fullmatch(r"[a-z][a-z0-9.+-]*", word)
        and word not in {"apt-get", "install", "y", "no-install-recommends", "rm"}
    }


def test_the_runtime_image_installs_procps_which_provides_the_ps_the_meter_needs() -> None:
    assert apt_packages(stage("runtime")) == {"procps"}
    assert "`procps`" in PAGE


def test_the_tex_image_is_the_ci_toolchain_plus_the_packages_the_page_names() -> None:
    tex = apt_packages(stage("worker-tex"))

    assert CI_TOOLCHAIN <= tex
    assert tex - CI_TOOLCHAIN == {"zip", "tidy"}
    for name in sorted(tex - CI_TOOLCHAIN):
        assert f"`{name}`" in PAGE, f"WORKER_IMAGE.md does not name {name}"


MUSIC = {"ffmpeg", "fluidsynth", "fluid-soundfont-gm", "lilypond"}


def test_the_music_image_is_the_album_programs_plus_procps_and_the_page_names_each() -> None:
    music = apt_packages(stage("worker-music"))

    assert music == MUSIC | {"procps"}
    for name in sorted(music):
        assert f"`{name}`" in PAGE, f"WORKER_IMAGE.md does not name {name}"


def test_the_music_image_ships_the_licence_notice_and_the_runtime_stays_the_default() -> None:
    body = stage("worker-music")

    assert (
        "deploy/docker/music-notice.txt /usr/share/doc/engineering-influence-music/NOTICE" in body
    )
    assert (ROOT / "deploy" / "docker" / "music-notice.txt").is_file()
    headers = re.findall(r"^FROM [^\n]+$", DOCKERFILE, flags=re.MULTILINE)
    assert headers[-1].endswith(" AS runtime")  # still last, so still the default target
    assert "HOME=/tmp" in body and "USER app" in body


def test_the_ci_music_job_installs_the_music_packages_and_fails_on_a_skipped_test() -> None:
    workflow = yaml.safe_load(
        (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    )
    steps = workflow["jobs"]["toolchain-music"]["steps"]
    install = next(step for step in steps if step.get("name") == "Install the album programs")
    tests = next(step for step in steps if "album toolchain tests" in step.get("name", ""))

    assert set(install["env"]["PACKAGES"].split()) == MUSIC
    assert "-m toolchain tests/toolchain/test_album_*.py" in tests["run"]
    assert "--color=no" in tests["run"] and "grep -q ' SKIPPED'" in tests["run"]
    assert "pipefail" in tests["run"] and "exit 1" in tests["run"]
    smoke = next(step for step in steps if step.get("name", "").startswith("Run each program"))
    assert "--read-only" in smoke["run"] and "set -o pipefail" in smoke["run"]
    assert "lilypond -o" in smoke["run"] and "-c:a flac" in smoke["run"]
    tex = workflow["jobs"]["toolchain"]["steps"]
    for program in ("lilypond", "fluidsynth", "ffmpeg"):
        assert not any(program in str(step).lower() for step in tex)
    tex_tests = next(step for step in tex if "pytest -m toolchain" in str(step.get("run", "")))
    assert "--ignore-glob='tests/toolchain/test_album_*'" in tex_tests["run"]


def test_the_ci_toolchain_job_installs_the_same_packages_the_page_describes() -> None:
    workflow = yaml.safe_load(
        (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    )
    steps = workflow["jobs"]["toolchain"]["steps"]
    install = next(step for step in steps if step.get("name") == "Install the TeX toolchain")

    assert set(install["env"]["PACKAGES"].split()) == CI_TOOLCHAIN
