# How this distribution is made

The `ramona` branch is an upstream ImageJ release (the one Fiji ships) plus our
patches and this directory. The `main` branch is a copy of upstream.

GitHub Actions ([release.yml](../.github/workflows/release.yml)) takes the
official Fiji for each platform and replaces `ij.jar` and `WELCOME.md`. In the jar,
only the classes touched by the patches are replaced.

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
last, and it holds only the files we change: `ij.jar` and `WELCOME.md`. So Fiji's updater keeps everything else
current and leaves these alone, even when Fiji ships newer ones. Any other file
we change has to be added to `our_files` in `dist.py`, or the updater warns
users about "locally modified files".

This also means that **users stay on our ImageJ version until we release a
newer one**, so we need to follow when Fiji moves on.

## When Fiji moves to a new ImageJ version

The build then stops with "this Fiji does not ship ImageJ ...". A weekly run
checks for this. To move, for example, from 1.54p to 1.54r:

```
git fetch --tags https://github.com/imagej/ImageJ.git
git rebase --onto v1.54r v1.54p ramona
```

Then force-push the branch and tag a release. Drop patches that upstream has
merged. Once none remain this distribution has done its job; users can then go
back to the official Fiji by removing the `Ramona Optics` update site.

## Tests

- `tests/SmokeTest.java` opens compressed TIFFs and compares pixels and labels
  with uncompressed copies. `tests/make_fixtures.py` creates the images.
- `tests/launch.ijm` opens a Zstandard stack through the Fiji launcher.
- `tests/test_updater.sh` runs Fiji's real updater on our packages.

Starting Fiji on Linux registers it with your desktop. Set `HOME` to a scratch
directory when running these by hand.
