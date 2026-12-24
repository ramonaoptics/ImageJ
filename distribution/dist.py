#!/usr/bin/env python3
"""Turn an official Fiji into the Ramona Optics build of it.

    dist.py site     write the update site that serves our files
    dist.py package  put our files and that update site into a Fiji zip

Our files are the patched ij.jar, WELCOME.md and an empty jar that takes the
place of the FlowJ plugin, which this build leaves out.

Fiji's updater lets one update site override a file from another; the site
listed last wins. The packages therefore list our site after the official one.
Fiji then keeps updating everything else as usual, but never replaces our
files with the official ones.

The updater warns about "locally modified files" when a file that it knows has
a checksum that no update site lists. So every file of Fiji that we change has
to be on our update site as well.

Only the standard library and the "zip" command are needed.
"""
import argparse
import gzip
import hashlib
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from xml.sax.saxutils import quoteattr

SITE_NAME = "Ramona Optics"
WELCOME = Path(__file__).with_name("WELCOME.md")
# An update site cannot remove a file of another site: the updater ignores a
# record without a version when a lower site has one. A jar without classes
# and without plugins.config has the same effect and stays in place.
PLACEHOLDER = "plugins/FlowJ_-0.0.0-disabled.jar"
PLACEHOLDER_README = """\
This build of Fiji does not include the FlowJ plugin (FlowJ, SurfaceJ, VolumeJ
and Volume Reconstructor). This empty file takes its place, so that the updater
does not install the plugin again.

FlowJ itself is available from https://github.com/fiji/FlowJ
"""
# What JarDigest.java prints for the placeholder. test_updater.sh fails with
# "locally modified files" when this no longer matches.
PLACEHOLDER_CHECKSUM = "3d26651d3026a583245841b9525fc8a67536bd0f"
# How the files that carry a version in their name appear in Fiji's database.
VERSIONED = {
    "jars/ij.jar": r'jars/ij-1\.[^"/]*\.jar',
    "plugins/FlowJ_.jar": r'plugins/FlowJ_[^"/]*\.jar',
}
# Release v1.54p-ramona.1 changed this file without listing it on the update site.
UNLISTED_WELCOME = {
    "timestamp": "20261223011120",
    "checksum": "539b92de32bbaefefbd1b1117990d6754872b522",
    "filename": "WELCOME.md",
}


def read_gz(path):
    return gzip.decompress(Path(path).read_bytes()).decode("utf-8")


def write_gz(path, text):
    Path(path).write_bytes(gzip.compress(text.encode("utf-8"), mtime=0))


def released_versions(database):
    """Versions of each file in an earlier database of ours, current one last."""
    released = {}
    for plugin in ET.fromstring(read_gz(database)).findall("plugin"):
        versions = [dict(v.attrib) for v in plugin.findall("previous-version")]
        current = plugin.find("version").attrib
        versions.append(
            {
                "timestamp": current["timestamp"],
                "checksum": current["checksum"],
                "filename": plugin.attrib["filename"],
            }
        )
        released[file_key(plugin.attrib["filename"])] = versions
    return released


def file_key(filename):
    """The name without the version, which is how the updater matches files."""
    if filename.startswith("jars/ij-"):
        return "jars/ij.jar"
    if filename.startswith("plugins/FlowJ_"):
        return "plugins/FlowJ_.jar"
    return filename


def write_placeholder(directory):
    """Write the empty jar, the same bytes every time, and return its path."""
    path = Path(directory) / Path(PLACEHOLDER).name
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as jar:
        for name, text in (
            ("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\r\n\r\n"),
            ("README.txt", PLACEHOLDER_README),
        ):
            jar.writestr(zipfile.ZipInfo(name, (2000, 1, 1, 0, 0, 0)), text)
    return path


def our_files(args):
    """The files we change in Fiji: (name, source, checksum, description)."""
    # The updater's checksum of anything but a jar covers its name and content.
    welcome = hashlib.sha1(b"WELCOME.md" + WELCOME.read_bytes()).hexdigest()
    jar = Path(args.jar).resolve()
    return [
        (
            f"jars/{jar.name}",
            jar,
            args.checksum,
            "ImageJ with Zstandard TIFF support and metadata for compressed stacks.",
        ),
        ("WELCOME.md", WELCOME, welcome, "Welcome text of the Ramona Optics build."),
        (
            PLACEHOLDER,
            write_placeholder(args.scratch),
            PLACEHOLDER_CHECKSUM,
            "An empty file: this build does not include FlowJ.",
        ),
    ]


def plugin_xml(file, timestamp, previous=(), site=None):
    filename, source, checksum, description = file
    site_attribute = f"update-site={quoteattr(site)} " if site else ""
    lines = [
        f"<plugin {site_attribute}filename={quoteattr(filename)}>",
        f'<version checksum="{checksum}" timestamp="{timestamp}" '
        f'filesize="{source.stat().st_size}">',
        f"<description>{description}</description>",
        "</version>",
    ]
    # Without its checksum here, the updater would take an older release of
    # ours for a file the user modified, and would never update it.
    for v in previous:
        lines.append(
            f'<previous-version timestamp="{v["timestamp"]}" '
            f'timestamp-obsolete="{v.get("timestamp-obsolete", timestamp)}" '
            f'checksum="{v["checksum"]}" filename={quoteattr(v["filename"])}/>'
        )
    lines.append("</plugin>")
    return "\n".join(lines)


def make_site(args):
    released = released_versions(args.previous) if args.previous else {}
    if any(int(v[-1]["timestamp"]) >= int(args.timestamp) for v in released.values()):
        raise SystemExit("error: the previous release has a newer timestamp")
    released.setdefault("WELCOME.md", [UNLISTED_WELCOME])
    out = Path(args.out)
    plugins = []
    for file in our_files(args):
        filename, source, checksum, _ = file
        previous = [
            v for v in released.get(file_key(filename), []) if v["checksum"] != checksum
        ]
        # The updater downloads <site>/<filename>-<timestamp>
        target = out / f"{filename}-{args.timestamp}"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        plugins.append(plugin_xml(file, args.timestamp, previous))
        print(f"{out}: {filename}, {len(previous)} earlier versions")
    write_gz(
        out / "db.xml.gz",
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<pluginRecords>\n" + "\n".join(plugins) + "\n</pluginRecords>\n",
    )
    (out / "index.html").write_text(
        "<!doctype html><title>Fiji update site</title>"
        "<p>This is an update site for Fiji. See "
        '<a href="https://github.com/ramonaoptics/ImageJ">ramonaoptics/ImageJ</a>.\n'
    )


def patch_database(text, files, timestamp, url):
    """Point the records of our files at our update site."""
    for file in files:
        pattern = VERSIONED.get(file_key(file[0]), re.escape(file[0]))
        plugin = plugin_xml(file, timestamp, site=SITE_NAME)
        text, count = re.subn(
            rf'<plugin [^>]*filename="{pattern}"[^>]*>.*?</plugin>',
            lambda _: plugin,
            text,
            flags=re.DOTALL,
        )
        if count != 1:
            raise SystemExit(f"error: {count} records of {file[0]} in db.xml.gz")
    site = (
        f'<update-site name="{SITE_NAME}" url={quoteattr(url)} '
        f'description="Files changed in the Ramona Optics build." timestamp="0"/>\n    '
    )
    # After every other update site, which gives it the highest priority.
    first_plugin = text.index("<plugin ", text.index("<pluginRecords>"))
    return text[:first_plugin] + site + text[first_plugin:]


def package(args):
    archive = Path(args.zip).resolve()
    jar = Path(args.jar).resolve()
    files = our_files(args)
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        stock = [n for n in names if re.fullmatch(r"Fiji/jars/ij-1\.[^/]*\.jar", n)]
        expected = f"Fiji/jars/ij-{jar.stem.split('-')[1]}.jar"
        if stock != [expected]:
            raise SystemExit(f"error: expected {expected} in the zip, found {stock}")
        flowj = [n for n in names if re.fullmatch(r"Fiji/plugins/FlowJ_[^/]*\.jar", n)]
        if len(flowj) != 1:
            raise SystemExit(f"error: expected one FlowJ jar in the zip, found {flowj}")
        database = z.read("Fiji/db.xml.gz")
        checksums = z.read("Fiji/.checksums").decode("utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        fiji = Path(tmp) / "Fiji"
        (fiji / "jars").mkdir(parents=True)
        (fiji / "plugins").mkdir()
        for filename, source, *_ in files:
            shutil.copyfile(source, fiji / filename)
        write_gz(
            fiji / "db.xml.gz",
            patch_database(
                gzip.decompress(database).decode("utf-8"),
                files,
                args.timestamp,
                args.url,
            ),
        )
        # A cache of file checksums, which the updater fills in again.
        (fiji / ".checksums").write_text(
            "".join(
                line
                for line in checksums.splitlines(True)
                if "jars/ij-1." not in line
                and "WELCOME.md" not in line
                and "plugins/FlowJ_" not in line
            )
        )
        # Editing in place keeps permissions, symlinks and signatures intact.
        subprocess.run(["zip", "-q", "-d", archive, stock[0], flowj[0]], check=True)
        subprocess.run(["zip", "-q", "-r", "-D", archive, "Fiji"], cwd=tmp, check=True)
    print(f"{archive}: {stock[0]} replaced by {jar.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(required=True)
    site = commands.add_parser("site")
    site.set_defaults(run=make_site)
    site.add_argument("--previous", help="db.xml.gz of the previous release")
    site.add_argument("--out", required=True)
    pack = commands.add_parser("package")
    pack.set_defaults(run=package)
    pack.add_argument("--zip", required=True, help="official Fiji zip, edited in place")
    pack.add_argument("--url", required=True, help="address of our update site")
    for command in (site, pack):
        command.add_argument("--jar", required=True)
        command.add_argument("--checksum", required=True, help="from JarDigest.java")
        command.add_argument("--timestamp", required=True, help="YYYYMMDDhhmmss")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as args.scratch:
        args.run(args)


if __name__ == "__main__":
    main()
