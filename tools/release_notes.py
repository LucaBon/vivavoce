#!/usr/bin/env python3
"""Check the release notes of one version, and print the path of the file.

    python3 tools/release_notes.py 0.9.0
    .github/release-notes/0.9.0.md

``release.yml`` runs this twice on a version tag: before anything is
published, so that a release nobody described stops there, and again to hand
the file to ``gh release create``. Run it by hand before tagging.

The notes are a short file written for users, one per version, and not the
version's section of ``CHANGELOG.md``: that section is the full record, and
some are hundreds of lines long. The file is the body of the GitHub release
exactly as it is, and it links to the section. The link is what this script
can check, and it is worth checking: it names the version twice and the month
once, so notes copied from the last release fail here.

Not under ``docs/``: GitHub Pages would publish that folder, the draft of the
next version included. Standard library only: the job that runs it installs
nothing.
"""

from __future__ import annotations

import os
import re
import sys
from typing import List

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTES_DIR = os.path.join(".github", "release-notes")
CHANGELOG_URL = "https://github.com/LucaBon/vivavoce/blob/v{version}/CHANGELOG.md"

#: Marks notes that are not ready. Notes for the next version carry it until
#: the release, so renaming the file is not enough to publish them.
DRAFT = "DRAFT"


class NotesError(Exception):
    """Why this version cannot be released yet, in words for whoever tags."""


def changelog_heading(changelog: str, version: str) -> str:
    """The text of the ``## X.Y.Z — Month Year`` heading of ``version``."""
    named = [line for line in changelog.splitlines()
             if re.match(rf"#+\s.*(?<![\d.]){re.escape(version)}(?![\d.]*\d)",
                         line)]
    if not named:
        raise NotesError(f"CHANGELOG.md has no section for {version}")
    for line in named:
        if re.fullmatch(rf"## {re.escape(version)} — [A-Z][a-z]+ \d{{4}}", line):
            return line[3:]
    raise NotesError(f"CHANGELOG.md writes {version} as {named[0]!r}: "
                     f"expected '## {version} — Month Year'")


def anchor(heading: str) -> str:
    """The anchor GitHub gives a heading: ``090--december-2026``."""
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def changelog_link(changelog: str, version: str) -> str:
    return (CHANGELOG_URL.format(version=version) + "#"
            + anchor(changelog_heading(changelog, version)))


def checked_path(version: str, root: str = ROOT) -> str:
    """Repo-relative path of the notes of ``version``, or ``NotesError``."""
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise NotesError(f"{version!r} is not a version: expected X.Y.Z")
    path = os.path.join(NOTES_DIR, version + ".md")
    shown = path.replace(os.sep, "/")
    try:
        with open(os.path.join(root, path), encoding="utf-8") as f:
            notes = f.read()
    except FileNotFoundError:
        raise NotesError(f"no release notes for {version}: write {shown} "
                         f"(RELEASING.md, step 2)") from None
    if DRAFT in notes:
        raise NotesError(f"{shown} is still marked {DRAFT}")
    with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as f:
        link = changelog_link(f.read(), version)
    if link not in notes:
        raise NotesError(f"{shown} does not link to its changelog section, "
                         f"{link}")
    if "### " not in notes:
        raise NotesError(f"{shown} says nothing: it has no '### ' section")
    return shown


def main(argv: List[str]) -> int:
    if len(argv) != 1:
        print("usage: release_notes.py X.Y.Z", file=sys.stderr)
        return 2
    try:
        print(checked_path(argv[0]))
    except NotesError as exc:
        # On stderr, because stdout is the path; the runner reads both.
        print(f"::error::{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
