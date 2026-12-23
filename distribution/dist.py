#!/usr/bin/env python3
"""Turn an official Fiji into the Ramona Optics build of it.

    dist.py site     write the update site that serves the patched ij.jar
    dist.py package  put the patched ij.jar and that update site into a Fiji zip

Fiji's updater lets one update site override a file from another; the site
listed last wins. The packages therefore list our site after the official one.
Fiji then keeps updating everything else as usual, but never replaces our
ij.jar with the unpatched one.

Only the standard library and the "zip" command are needed.
"""
import argparse
import gzip
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from xml.sax.saxutils import quoteattr

SITE_NAME = "Ramona Optics"
DESCRIPTION = "ImageJ with Zstandard TIFF support and metadata for compressed stacks."
IJ_PLUGIN = re.compile(
    r'<plugin [^>]*filename="jars/ij-1\.[^"/]*\.jar"[^>]*>.*?</plugin>', re.DOTALL
)


def read_gz(path):
    return gzip.decompress(Path(path).read_bytes()).decode("utf-8")


def write_gz(path, text):
    Path(path).write_bytes(gzip.compress(text.encode("utf-8"), mtime=0))


def released_versions(database):
    """All versions listed in an earlier database of ours, current one last."""
    plugin = ET.fromstring(read_gz(database)).find("plugin")
    versions = [dict(v.attrib) for v in plugin.findall("previous-version")]
    current = plugin.find("version").attrib
    versions.append(
        {
            "timestamp": current["timestamp"],
            "checksum": current["checksum"],
            "filename": plugin.attrib["filename"],
        }
    )
    return versions


def plugin_xml(filename, checksum, timestamp, size, previous=(), site=None):
    site_attribute = f"update-site={quoteattr(site)} " if site else ""
    lines = [
        f"<plugin {site_attribute}filename={quoteattr(filename)}>",
        f'<version checksum="{checksum}" timestamp="{timestamp}" filesize="{size}">',
        f"<description>{DESCRIPTION}</description>",
        "<author>Wayne Rasband</author>",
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
    jar = Path(args.jar)
    previous = released_versions(args.previous) if args.previous else []
    previous = [v for v in previous if v["checksum"] != args.checksum]
    if any(int(v["timestamp"]) >= int(args.timestamp) for v in previous):
        raise SystemExit("error: an earlier release has a newer timestamp")
    filename = f"jars/{jar.name}"
    out = Path(args.out)
    (out / "jars").mkdir(parents=True, exist_ok=True)
    # The updater downloads <site>/<filename>-<timestamp>
    shutil.copyfile(jar, out / f"{filename}-{args.timestamp}")
    plugin = plugin_xml(
        filename, args.checksum, args.timestamp, jar.stat().st_size, previous
    )
    write_gz(
        out / "db.xml.gz",
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f"<pluginRecords>\n{plugin}\n</pluginRecords>\n",
    )
    (out / "index.html").write_text(
        "<!doctype html><title>Fiji update site</title>"
        "<p>This is an update site for Fiji. See "
        '<a href="https://github.com/ramonaoptics/ImageJ">ramonaoptics/ImageJ</a>.\n'
    )
    print(f"{out}: {filename}, {len(previous)} earlier versions")


def patch_database(text, jar, checksum, timestamp, url):
    """Point the ij.jar record of an installed Fiji at our update site."""
    plugin = plugin_xml(
        f"jars/{jar.name}", checksum, timestamp, jar.stat().st_size, site=SITE_NAME
    )
    text, count = IJ_PLUGIN.subn(lambda _: plugin, text)
    if count != 1:
        raise SystemExit(f"error: expected one ij.jar in db.xml.gz, found {count}")
    site = (
        f'<update-site name="{SITE_NAME}" url={quoteattr(url)} '
        f'description="{DESCRIPTION}" timestamp="0"/>\n    '
    )
    # After every other update site, which gives it the highest priority.
    first_plugin = text.index("<plugin ", text.index("<pluginRecords>"))
    return text[:first_plugin] + site + text[first_plugin:]


def package(args):
    archive = Path(args.zip).resolve()
    jar = Path(args.jar).resolve()
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        stock = [n for n in names if re.fullmatch(r"Fiji/jars/ij-1\.[^/]*\.jar", n)]
        expected = f"Fiji/jars/ij-{jar.stem.split('-')[1]}.jar"
        if stock != [expected]:
            raise SystemExit(f"error: expected {expected} in the zip, found {stock}")
        database = z.read("Fiji/db.xml.gz")
        checksums = z.read("Fiji/.checksums").decode("utf-8")
        welcome = z.read("Fiji/WELCOME.md").decode("utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        fiji = Path(tmp) / "Fiji"
        (fiji / "jars").mkdir(parents=True)
        shutil.copyfile(jar, fiji / "jars" / jar.name)
        write_gz(
            fiji / "db.xml.gz",
            patch_database(
                gzip.decompress(database).decode("utf-8"),
                jar,
                args.checksum,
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
            )
        )
        (fiji / "WELCOME.md").write_text(
            welcome.rstrip() + "\n\n"
            "## About this build\n\n"
            f"This is an unofficial build of Fiji ({jar.stem}), provided by\n"
            "[Ramona Optics](https://github.com/ramonaoptics/ImageJ). It differs from\n"
            "the official one in `ij.jar`, which adds Zstandard TIFF support and keeps\n"
            "the metadata of compressed stacks, and in the update site for that file.\n"
            "Please report problems with this build\n"
            "[to us](https://github.com/ramonaoptics/ImageJ/issues) first.\n"
        )
        # Editing in place keeps permissions, symlinks and signatures intact.
        subprocess.run(["zip", "-q", "-d", archive, stock[0]], check=True)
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
    args.run(args)


if __name__ == "__main__":
    main()
