# Releasing Vivavoce

Branching is git-flow: work lands on `develop` through a PR, and a release is
`develop` merged into `main` and tagged. `main` is the released line.

**The one rule that bites: the tag is not optional.** `ha-addon/Dockerfile`
downloads `refs/tags/v${BUILD_VERSION}.tar.gz`, where `BUILD_VERSION` is the
version in `ha-addon/config.yaml`. Bump the version without pushing the
matching tag and every Home Assistant add-on build fails with a 404. That is
deliberate — a loud failure at release time beats silently shipping unreleased
code — but it means **the version bump and the tag go out together**, in one
push (step 4).

For the same reason, **`main` only ever receives a release**. Two things read
`main` directly: the Supervisor, which offers the version in
`ha-addon/config.yaml`, and GitHub Pages, which publishes the demo. Work that is
not being released stays on `develop`.

## Steps

### 1. Bump the version in both files, and the pins that quote it

They are hand-edited copies of one number (`uv.lock` holds it too, but `uv`
rewrites that one: run `uv lock` and commit the result):

- `pyproject.toml` → `version = "X.Y.Z"`
- `ha-addon/config.yaml` → `version: "X.Y.Z"`

`tests/test_packaging.py::test_addon_version_matches_pyproject` fails if they
disagree, so you cannot forget the second one.

The HA Supervisor compares its copy against what is installed to decide whether
an update exists — a stale app version means users are never offered the
update.

There is a **third** hand-edited copy, and until 2026-08-26 nothing watched it:
the image tag `DEPLOY.md` tells people to pin, written as a backticked
`:X.Y.Z` with a `:X.Y` beside it. It recommended the 0.3.0 tag for weeks
against a declared 0.2.0, which does not fail here — it fails at
`docker pull`, with a manifest-unknown error, on the machine of somebody
following the install guide to the letter.
`test_docs_quote_the_declared_version` now fails if a doc quotes a tag that is
not the declared version, so update `DEPLOY.md` in the same edit.

And a **fourth**, generated rather than typed: the public demo
(`docs/demo/`) downloads the engine from jsDelivr **at the release tag**, and
`docs/demo/core-files.json` names it. Regenerate it with the bump:

```bash
uv run python tools/demo_core_files.py
```

`tests/test_demo.py` fails until you do. The tag, not `@main`, because Pages
publishes `main` within minutes while jsDelivr serves a moved branch from its
cache for hours — and the tag is the `main` merge commit (step 4), so the page
and the engine it runs are the same tree.

Until the bump, `develop` lists the engine files it has today beside the
**previous** tag, which may not have them all. Nobody sees that on `develop`,
because Pages publishes only `main`. On `main` it is a broken demo: every module
added since the last release answers 404. So the order is: bump the version,
regenerate the list, merge, then push `main` and the tag together.

### 2. Write the CHANGELOG entries, and the release notes

In `CHANGELOG.md`, rename `## Unreleased` to `## X.Y.Z — <Month Year>`, dated
when it actually reaches `main` (not when the work started). Keep that exact
form, long dash included: the release notes link to it.
`test_changelog_documents_the_current_version` checks the heading exists.

Sections in use: `### New`, `### Changed`, `### Fixed`, `### Removed`,
`### Internal` (CI, tests, build — anything that does not change what a user
sees).

Then `ha-addon/CHANGELOG.md`, which is the app's own and is **not** a copy of
the root one: rename its `## [Non rilasciato]` heading to
`## [X.Y.Z] - YYYY-MM-DD`. It is in Italian, like everything else in that
folder, and it deliberately leaves out what does not reach someone installing
the app — the published Docker image, the optional engines the app's image does
not ship. `test_the_addon_has_its_own_changelog` fails while the version has no
heading there.

Last, the notes that become the GitHub release. They are for users: what is
new for them and what changes when they update, on one screen, with a link to
the full changelog. Rename `.github/release-notes/next.md` to `X.Y.Z.md`, or
write it if there is none, fill in the last two lines, and delete the DRAFT
comment. Then:

```bash
python3 tools/release_notes.py X.Y.Z    # prints the path, or what is missing
```

`tests/test_release_notes.py` fails while the declared version has no notes.
The file is published as it is, so what you read is what users get.

### 3. Merge to `main`, without pushing yet

```bash
git checkout develop && git pull
uv run pytest                       # green before anything leaves develop

git checkout main && git pull
git merge --no-ff develop -m "Merge branch 'develop' into main"
```

### 4. Tag it, and push both at once

```bash
git tag -a vX.Y.Z -m "Vivavoce X.Y.Z" main
git push --atomic origin main vX.Y.Z
```

The tag must point at the **`main` merge commit**, so the tagged tree is
exactly what a release build downloads. Tag *after* the merge, never before.

`--atomic` means both arrive or neither does. Pushed one after the other, there
is a gap in which `main` names a tag that does not exist: the demo 404s on its
engine files, and a Supervisor that looks at that moment is offered an update it
cannot build. If the push is refused, `main` moved: delete the local tag
(`git tag -d vX.Y.Z`), pull, and repeat from the merge.

A minute later, open the [demo](https://lucabon.github.io/vivavoce/demo/) and
play one sentence.

### 5. Watch the release workflow publish the image and the release

Pushing the tag starts `.github/workflows/release.yml`, which builds the image
for amd64 and arm64 and pushes it to GHCR as `:X.Y.Z`, `:X.Y` and `:latest`.
It refuses to publish if the tag disagrees with `pyproject.toml`, which is the
mistake this whole file exists to prevent, or if the release notes are missing
— so a red `verify` job usually means step 1 or 2 was half-done, not that the
build is broken.

Alongside it, the `addon` job builds the **add-on** image for every
architecture the app declares, from the tag you just pushed — the same tarball
URL a Supervisor will fetch — starts each one, and reads the version back out
of it. That job publishes nothing; it exists so a 404, a base image that
moved, or an `apk` package that stopped resolving surfaces here rather than in
somebody's Home Assistant.

When the image is published and every add-on leg is green, the `release` job
creates the GitHub release from `.github/release-notes/X.Y.Z.md`. It leaves a
release that already exists alone, so re-running the workflow is safe, and so
is correcting the text on GitHub. If an add-on leg fails, the image is out but
the release is not: fix the cause, then re-run the failed jobs.

A manual run (`workflow_dispatch`) builds everything and publishes nothing, even
when it is started on a tag. To publish again, re-run the tag's own run.

Nothing else needs doing: the token is the workflow's own `GITHUB_TOKEN`. To
create a release by hand, for a tag older than this job:

```bash
gh release create vX.Y.Z --repo LucaBon/vivavoce --verify-tag --latest=false --title "Vivavoce X.Y.Z" --notes-file .github/release-notes/X.Y.Z.md
```

`--latest=false` keeps the "Latest" label where it is. Use `--latest` only for
the newest version.

### 6. Check CI and the add-on build

CI runs on the push to `main`: the suite on Python 3.9–3.14, on Windows and on
ARM, the browser tests, the optional speech engines, the linter and
`compileall`, and the root Docker image in its three variants (base, ASR, wake
word), each one started and stopped. Note it does **not** run on the tag —
tags are the release workflow's business, which is why that workflow re-checks
the packaging invariants itself.

The add-on image **is** built now, on both sides, so there is nothing to do by
hand. CI's own `addon` job builds it on every push, for every architecture the
app declares — but from the newest tag that already exists, not from the
version in `config.yaml`, because between releases that version is deliberately
untagged and the Dockerfile 404s on it by design. So CI proves the Dockerfile
and the base images still work; the release workflow is what proves *this*
release.

Adding or removing an architecture is two lines, and neither is in `.github/`:
one under `arch:` in `ha-addon/config.yaml`, one under `build_from:` in
`ha-addon/build.yaml`. Both workflows derive their matrix from those two files
through `tools/ci_addon_matrix.py` and share the build steps through
`.github/actions/addon-image`, so the architecture list exists once.
`tests/test_packaging.py` fails if a name you add is one that script has no
Docker platform for, rather than letting the leg build for the host instead.

To reproduce a failure from either locally, one architecture at a time:

```bash
docker build \
  --platform linux/arm64 \
  --build-arg BUILD_FROM=ghcr.io/home-assistant/aarch64-base:3.23 \
  --build-arg BUILD_VERSION=X.Y.Z \
  -t vivavoce-addon-check ha-addon
docker run --rm --platform linux/arm64 \
  --entrypoint sh vivavoce-addon-check -c "ls /app"
docker rmi vivavoce-addon-check
```

Expect `deploy engine localvoice pyproject.toml tools`. A 404 means the tag is
missing or misnamed — the directory inside the tarball drops the leading `v`
(`v0.2.0` → `vivavoce-0.2.0/`), which the Dockerfile already accounts for.
Non-native architectures need QEMU registered once per boot
(`docker run --privileged --rm tonistiigi/binfmt --install arm64,arm`); the
workflows do it with `docker/setup-qemu-action`.

## Notes

- **Image users** track `:latest` (or a pinned `:X.Y`), not the git tag — but
  the tag is what publishes the image, so it is no longer optional for them
  either. The HA add-on remains the consumer that resolves a tag by name.
- **The add-on slug** changed at 0.2.0 (`squeezesay` → `vivavoce`), so the
  Supervisor treats it as a new add-on for anyone from before then: they
  reinstall rather than update, and version comparison never enters into it.
- **Version numbers** are pre-1.0: features → minor bump, build/CI/docs-only →
  patch bump, or fold them into the next real release rather than shipping a
  version whose only content is plumbing.
