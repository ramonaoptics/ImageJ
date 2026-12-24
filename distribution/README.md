# How this distribution is made

The `ramona` branch is an upstream ImageJ release (the one Fiji ships) plus our
patches and this directory. The `main` branch is a copy of upstream.

GitHub Actions ([release.yml](../.github/workflows/release.yml)) takes the
official Fiji for each platform and replaces `ij.jar`, `WELCOME.md` and the
FlowJ plugin. In `ij.jar`, only the classes touched by the patches are replaced.
The FlowJ plugin is replaced by an empty jar, see "Leaving out a plugin" below.

## Making a release

```
git switch ramona && git pull
git tag v1.54p-ramona.1
git push origin v1.54p-ramona.1
```

The tag is the upstream ImageJ version plus our own counter. The workflow runs
the tests, packages all platforms, publishes the GitHub release and finally
updates the update site, which offers the new version to existing users.

To try the packages without releasing, run the workflow by hand from the
Actions tab. The packages are then attached to the run.

## Updates

Fiji updates itself from update sites. If two sites have the same file, the one
listed last wins. Our packages list `https://ramonaoptics.github.io/ImageJ/`
last, and it holds only the files we change: `ij.jar`, `WELCOME.md` and the
placeholder for FlowJ. So Fiji's updater keeps everything else
current and leaves these alone, even when Fiji ships newer ones. Any other file
we change has to be added to `our_files` in `dist.py`, or the updater warns
users about "locally modified files".

This also means that **users stay on our ImageJ version until we release a
newer one**, so we need to follow when Fiji moves on.

## Leaving out a plugin

An update site cannot remove a file that another site provides: the updater
ignores a record without a version when a site listed earlier has one. Deleting
the jar by hand does not last either, the next update installs it again.

So our site provides `plugins/FlowJ_-0.0.0-disabled.jar` in its place: a jar
with a README and nothing else, which `dist.py` writes. The updater treats it as
the current version of FlowJ, whatever version Fiji ships, and replaces the real
plugin with it. Its checksum is a constant in `dist.py`; when the content of the
placeholder changes, take the new one from `JarDigest.java`.

## When Fiji moves to a new ImageJ version

The build then stops with "this Fiji does not ship ImageJ ...". A weekly run
checks for this. To move, for example, from 1.54p to 1.54r:

```
git fetch --tags https://github.com/imagej/ImageJ.git
git rebase --onto v1.54r v1.54p ramona
```

Then force-push the branch and tag a release. Leave out patches that the new
version already has. [CLAUDE.md](../CLAUDE.md) lists our patches, how to tell
that one is no longer needed, and what to do when none remain.

## Tests

- `tests/SmokeTest.java` opens compressed TIFFs and compares pixels and labels
  with uncompressed copies. `tests/make_fixtures.py` creates the images.
- `tests/launch.ijm` opens a Zstandard stack through the Fiji launcher.
- `tests/test_updater.sh` runs Fiji's real updater on our packages. It also
  checks that no update brings FlowJ back.

Starting Fiji on Linux registers it with your desktop. Set `HOME` to a scratch
directory when running these by hand.
