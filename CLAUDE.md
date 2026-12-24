# ramonaoptics/ImageJ

## Purpose

This repository publishes a refreshed [Fiji](https://fiji.sc/): the official
Fiji plus a few ImageJ improvements that we have proposed upstream and do not
want our users to wait for.

It is a bridge, not a competing fork. Every addition is meant to become standard
in ImageJ, and we drop our copy when it does. The ideal number of patches is
zero. So:

- Keep the difference to upstream small. Fix bugs and add features only where
  one of the additions below needs it, or when a maintainer asks for a new one.
- Propose every change to ImageJ itself upstream as well.
- In anything public, be friendly and give credit. This is an unofficial build
  of other people's work.

## Our additions

Update this section in the same commit that adds, changes or drops a patch.
Status last checked: 2026-12-23.

### 1. Zstandard TIFFs open with ImageJ's own reader

- **Upstream:** [imagej/ImageJ#299](https://github.com/imagej/ImageJ/pull/299), open
- **Commit:** "Add ZSTD support for ImageJ's native image TIFF reader"
- **Why:** without it, Fiji opens these files through the Bio-Formats import
  dialog, which confuses new users.
- **What:** new `ij/io/ZstdDecoder.java`, which uses the zstd-jni or aircompressor
  library already in Fiji; small changes in `FileInfo`, `ImageReader`, `TiffDecoder`.
- **Limits:** does not cover tiled TIFF or BigTIFF, which ImageJ's reader does
  not support with any compression, nor `.ome.tif`, which ImageJ passes to
  Bio-Formats on purpose. Those can still show the Bio-Formats dialog.
- **Drop when:** the official Fiji passes the `*_zstd*.tif` cases of the smoke test.

### 2. Compressed stacks keep their metadata

- **Upstream:** [imagej/ImageJ#300](https://github.com/imagej/ImageJ/pull/300), open
- **Commit:** "Unify metadata path between uncompressed and compressed"
- **Why:** slice labels, ROI, overlay and properties were lost when opening
  compressed stacks, so channels had no names.
- **What:** `FileOpener.setStackMetadata()`, called from `Opener.openTiffStack()`.
- **Drop when:** the official Fiji passes the `gray*_zlib.tif` cases of the smoke
  test. (`rgb_zlib.tif` always passes, it has no labels.)

### Not a patch to ImageJ

`WELCOME.md` in the packages has a section about this build. It goes away with
the distribution.

The FlowJ plugin is left out, because it gets in the way of other plugins that
we use. A maintainer asked for this on 2026-12-24, and it is not proposed
upstream. An empty jar on our update site takes its place, see "Leaving out a
plugin" in `distribution/README.md`. Bringing FlowJ back has not been tried.
Dropping the placeholder from the site is probably not enough, because the
updater would then take the installed placeholder for a file the user modified.
Test it with `tests/test_updater.sh` first.

## Is an addition standard yet?

What counts is the ImageJ version **that Fiji ships**, not whether the pull
request is merged. ImageJ changes may also arrive as ordinary commits while the
pull request stays open, so test the behaviour. On Linux:

```
curl -fLO https://downloads.imagej.net/fiji/latest/fiji-latest-linux64-jdk.zip
unzip -q fiji-latest-linux64-jdk.zip -d official
official/Fiji/java/linux64/*/bin/java -Djava.awt.headless=true \
  -cp "official/Fiji/jars/*" distribution/tests/SmokeTest.java distribution/tests/data
```

As of Fiji with ImageJ 1.54p, 10 of the 11 images fail there. Every addition
needs a test like this: one that fails with the official Fiji.

## Dropping an addition

One of several:

1. Leave out its commit when moving to the ImageJ version that has it (see
   "When Fiji moves to a new ImageJ version" in `distribution/README.md`).
2. Keep its tests, they now guard against regressions.
3. Remove it from this file, `README.md` and `distribution/release-notes.md`.
4. Release.

The last one: **do not just stop, and do not tell users to remove the update
site first.** Installed copies stay on our `ij.jar`, and in a command-line test,
removing the site and then updating left Fiji without any `ij.jar`. Instead:

1. Publish a final update site that serves the official `ij-<version>.jar` and
   the official `WELCOME.md`. `dist.py site` can do this, given those files and
   the previous `db.xml.gz`. This was tested by hand from ramona.1 and ramona.2
   and gives files identical to the official ones. `build_jar.sh` and
   `release.yml` do not support it yet, as they expect at least one patch.
2. Keep that site online, so that everyone gets there.
3. Only then is it safe to remove the site from an installation.

## How it works

Read `distribution/README.md` for building, releasing and updating. In short:

- `ramona` (default branch) is the upstream tag of the ImageJ version that Fiji
  ships, plus one commit per addition, plus `distribution/`. `main` is upstream.
- `.github/workflows/release.yml` tests every push. A tag `v<ImageJ>-ramona.<n>`
  also publishes a release and the update site.
- The update site (GitHub Pages) overrides files of the official one.

## Rules that are easy to break

- **A tag reaches users at once**, through their updater. Tag only when a
  maintainer asks for a release. Never move or reuse a tag.
- **Every Fiji file we change must be in `our_files` in `distribution/dist.py`.**
  Otherwise users see "There are locally modified files!".
- **Each release needs `db.xml.gz` from the one before.** It holds the checksums
  by which the updater recognizes our older files. Do not delete it from releases.
- Keep `VERSION` in `ij/ImageJ.java` as upstream has it. Our own version is only
  in the tag, the file names and the jar manifest.
- Headless tests do not show dialogs. Check what users see, such as the
  Bio-Formats dialog or the updater, in the real GUI, for example with Xvfb.
- Starting Fiji on Linux registers it with the desktop of the current user. Set
  `HOME` to a scratch directory or use a container.
