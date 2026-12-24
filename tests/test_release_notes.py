"""The notes a GitHub release is made from, and the step that makes it."""

import importlib.util
import os
import re
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTES = os.path.join(ROOT, ".github", "release-notes")


def _load():
    path = os.path.join(ROOT, "tools", "release_notes.py")
    spec = importlib.util.spec_from_file_location("release_notes", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _load()

CHANGELOG = """# Changelog

## Unreleased

## 1.10.0 — May 2027

### New

- Something, first seen in 1.1.0.

## 1.1.0 — March 2027
"""


def _tree(tmp_path, notes=None, version="1.1.0", changelog=CHANGELOG):
    (tmp_path / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
    folder = tmp_path / ".github" / "release-notes"
    folder.mkdir(parents=True)
    if notes is not None:
        (folder / f"{version}.md").write_text(notes, encoding="utf-8")
    return str(tmp_path)


LINK = ("https://github.com/LucaBon/vivavoce/blob/v1.1.0/CHANGELOG.md"
        "#110--march-2027")
GOOD = f"Hello.\n\n### New\n\n- A thing.\n\n[Full changelog]({LINK})\n"


def test_the_link_goes_to_the_section_of_that_version():
    assert tool.changelog_link(CHANGELOG, "1.1.0") == LINK
    assert tool.changelog_link(CHANGELOG, "1.10.0").endswith("#1100--may-2027")


def test_good_notes_pass(tmp_path):
    root = _tree(tmp_path, GOOD)
    assert tool.checked_path("1.1.0", root) == ".github/release-notes/1.1.0.md"


@pytest.mark.parametrize("version", ["1.1", "v1.1.0", "next", "../1.1.0", ""])
def test_only_a_version_is_looked_up(version, tmp_path):
    with pytest.raises(tool.NotesError, match="not a version"):
        tool.checked_path(version, _tree(tmp_path, GOOD))


def test_missing_notes_are_named(tmp_path):
    with pytest.raises(tool.NotesError,
                       match=r"no release notes.*release-notes/1\.1\.0\.md"):
        tool.checked_path("1.1.0", _tree(tmp_path))


def test_a_version_the_changelog_does_not_have(tmp_path):
    root = _tree(tmp_path, GOOD, version="1.2.0")
    with pytest.raises(tool.NotesError, match="no section for 1.2.0"):
        tool.checked_path("1.2.0", root)


@pytest.mark.parametrize("heading", [
    "## [1.1.0] - 2027-03-01", "## 1.1.0 - March 2027", "## v1.1.0 — March 2027",
    "### 1.1.0 — March 2027", "## 1.1.0", "## 1.1.0 — marzo 2027"])
def test_a_changed_heading_format_is_said_as_such(heading, tmp_path):
    changelog = CHANGELOG.replace("## 1.1.0 — March 2027", heading)
    with pytest.raises(tool.NotesError, match="CHANGELOG.md writes 1.1.0 as"):
        tool.checked_path("1.1.0", _tree(tmp_path, GOOD, changelog=changelog))


@pytest.mark.parametrize("notes, why", [
    ("<!-- DRAFT -->\n" + GOOD, "still marked DRAFT"),
    (GOOD.replace("v1.1.0", "v1.0.0"), "does not link"),
    (GOOD.replace("#110--march", "#110--april"), "does not link"),
    (f"[Full changelog]({LINK})\n", "says nothing"),
    ("", "does not link"),
])
def test_notes_that_are_not_ready_are_refused(notes, why, tmp_path):
    with pytest.raises(tool.NotesError, match=why):
        tool.checked_path("1.1.0", _tree(tmp_path, notes))


# -- the files in the repository -----------------------------------------------

def _declared():
    with open(os.path.join(ROOT, "pyproject.toml"), encoding="utf-8") as f:
        return re.search(r'^version\s*=\s*"([^"]+)"', f.read(), re.M).group(1)


def test_the_declared_version_has_its_notes():
    # So a bump without notes is red on the branch, and not at the tag.
    tool.checked_path(_declared())


@pytest.mark.parametrize("name", sorted(os.listdir(NOTES)))
def test_every_file_is_either_ready_or_the_draft(name):
    with open(os.path.join(NOTES, name), encoding="utf-8") as f:
        text = f.read()
    if name == "next.md":
        assert tool.DRAFT in text
        return
    version = name[:-len(".md")]
    tool.checked_path(version)
    pins = set(re.findall(r"vivavoce:(\S+?)`", text))
    assert pins == {version}, f"{name} names the image {pins}"


# -- the step of release.yml, run against a pretend gh -------------------------

GH = """#!/bin/sh
printf '%s\\n' "$*" >> "$GH_LOG"
[ "$2" = view ] && exit "$GH_VIEW"
exit 0
"""


def _create_release(tmp_path, tag, exists):
    yaml = pytest.importorskip("yaml")
    if os.name != "posix" or not shutil.which("bash"):
        pytest.skip("the step is a bash script for a Linux runner")
    with open(os.path.join(ROOT, ".github", "workflows", "release.yml"),
              encoding="utf-8") as f:
        steps = yaml.safe_load(f)["jobs"]["release"]["steps"]
    script = next(s["run"] for s in steps if "gh release" in s.get("run", ""))
    gh = tmp_path / "gh"
    gh.write_text(GH, encoding="utf-8")
    gh.chmod(0o755)
    log = tmp_path / "log"
    log.write_text("", encoding="utf-8")
    env = dict(os.environ, GITHUB_REF=f"refs/tags/{tag}", GH_LOG=str(log),
               GITHUB_REPOSITORY="LucaBon/vivavoce",
               GH_VIEW="0" if exists else "1",
               PATH=f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    out = subprocess.run(["bash", "-e", "-c", script], cwd=ROOT, env=env,
                         capture_output=True, text=True)
    return out, log.read_text(encoding="utf-8").splitlines()


def test_a_new_tag_creates_its_release(tmp_path):
    version = _declared()
    out, calls = _create_release(tmp_path, f"v{version}", exists=False)
    assert out.returncode == 0, out.stderr
    assert calls[-1] == (
        f"release create v{version} --repo LucaBon/vivavoce --verify-tag "
        f"--title Vivavoce {version} "
        f"--notes-file .github/release-notes/{version}.md")


def test_running_it_again_leaves_the_release_alone(tmp_path):
    out, calls = _create_release(tmp_path, f"v{_declared()}", exists=True)
    assert out.returncode == 0, out.stderr
    assert "already exists" in out.stdout
    assert [c.split()[1] for c in calls] == ["view"]


def test_without_notes_nothing_is_asked_of_github(tmp_path):
    out, calls = _create_release(tmp_path, "v99.0.0", exists=False)
    assert out.returncode != 0
    assert "::error::no release notes for 99.0.0" in out.stderr
    assert calls == []
