#!/bin/bash
# Check that Fiji's own updater respects our update site.
#
# usage: test_updater.sh <official Linux Fiji zip> <jar> <checksum> <new work directory>
#
# Runs the real updater against a local copy of our update site and the live
# official one, and checks that:
#   1. a fresh package keeps the patched ij.jar when updating
#   2. a package of an older release of ours updates to the current one
#   3. an ordinary Fiji gets the patched ij.jar by adding our update site
#   4. none of them has the FlowJ plugin afterwards, only its empty placeholder
#
# Our releases are dated 2020 here, older than the official ij.jar, to show that
# a newer official one does not win.
#
# The work directory needs about 4 GB and is left in place.
set -euo pipefail

zip=$(realpath "$1")
jar=$(realpath "$2")
checksum=$3
mkdir "$4"
work=$(realpath "$4")
here=$(realpath "$(dirname "$0")/..")
port=${PORT:-8765}
url="http://127.0.0.1:$port/"
mkdir "$work/site"
python3 -m http.server "$port" --bind 127.0.0.1 --directory "$work/site" \
  > "$work/server.log" 2>&1 &
trap "kill $!" EXIT

updater() {  # <Fiji directory> <updater arguments...>
  local fiji=$1
  shift
  "$fiji"/java/linux64/*/bin/java -Djava.awt.headless=true \
    -Dimagej.dir="$fiji" -Dij.dir="$fiji" \
    -cp "$fiji/jars/*" net.imagej.updater.CommandLine "$@"
}

update() {  # Update, then apply the staged files as Fiji does when starting.
  local fiji=$1 file
  updater "$fiji" update 2>&1 | tee "$work/update.log"
  if grep "Could not update from site" "$work/update.log"; then
    echo "FAIL  an update site was not reachable"
    exit 1
  fi
  [[ -d "$fiji/update" ]] || return 0
  mkdir -p "$fiji/replaced"
  while read -r file; do
    mkdir -p "$fiji/$(dirname "$file")" "$fiji/replaced/$(dirname "$file")"
    if [[ -e "$fiji/$file" ]]; then
      mv "$fiji/$file" "$fiji/replaced/$file"
    fi
    # An empty staged file means: only remove the installed one.
    if [[ -s "$fiji/update/$file" ]]; then
      mv "$fiji/update/$file" "$fiji/$file"
    fi
  done < <(cd "$fiji/update" && find . -type f)
}

expect_patched() {  # <Fiji directory> <description>
  local found
  found=$(cd "$1/jars" && ls ij-1.*.jar)
  if [[ "$found" != "$(basename "$jar")" ]] || ! cmp "$1/jars/$found" "$jar"; then
    echo "FAIL  $2: found $found"
    exit 1
  fi
  echo "ok    $2"
}

expect_no_flowj() {  # <Fiji directory> <description>
  local found
  found=$(cd "$1/plugins" && ls FlowJ_*)
  if [[ "$found" != "FlowJ_-0.0.0-disabled.jar" ]] ||
    unzip -Z1 "$1/plugins/$found" | grep -E '\.class$|^plugins\.config$'; then
    echo "FAIL  $2: found $found"
    exit 1
  fi
  echo "ok    $2"
}

stage() {  # <name> <jar> <checksum> <timestamp>: package and unpack
  cp "$zip" "$work/$1.zip"
  python3 "$here/dist.py" package --zip "$work/$1.zip" --url "$url" \
    --jar "$2" --checksum "$3" --timestamp "$4"
  unzip -q "$work/$1.zip" -d "$work/$1"
}

# An older release of ours: the same jar with one extra file.
name=$(basename "$jar")
old="$work/${name%.*.jar}.0.jar"
cp "$jar" "$old"
echo old > "$work/old-release.txt"
(cd "$work" && zip -q "$old" old-release.txt)

stage fresh "$jar" "$checksum" 20200102000000
old_checksum=$("$work"/fresh/Fiji/java/linux64/*/bin/java \
  -cp "$work/fresh/Fiji/jars/*" "$here/JarDigest.java" "$old")
stage old "$old" "$old_checksum" 20200101000000

python3 "$here/dist.py" site --out "$work/previous-site" \
  --jar "$old" --checksum "$old_checksum" --timestamp 20200101000000
python3 "$here/dist.py" site --out "$work/site" \
  --previous "$work/previous-site/db.xml.gz" \
  --jar "$jar" --checksum "$checksum" --timestamp 20200102000000

expect_unmodified() {  # <Fiji directory> <description>
  # Otherwise users are greeted with "There are locally modified files!"
  updater "$1" list-modified | tee "$work/modified.log"
  if grep -F "(MODIFIED)" "$work/modified.log"; then
    echo "FAIL  $2"
    exit 1
  fi
  echo "ok    $2"
}

expect_unmodified "$work/fresh/Fiji" "a fresh package has no modified files"
expect_no_flowj "$work/fresh/Fiji" "a fresh package has no FlowJ"
update "$work/fresh/Fiji"
expect_patched "$work/fresh/Fiji" "updating keeps the patched ij.jar"
expect_no_flowj "$work/fresh/Fiji" "updating does not bring FlowJ back"

update "$work/old/Fiji"
expect_patched "$work/old/Fiji" "an older release updates to this one"
expect_unmodified "$work/old/Fiji" "it has no modified files afterwards"

unzip -q "$zip" -d "$work/stock"
updater "$work/stock/Fiji" add-update-site "Ramona Optics" "$url"
update "$work/stock/Fiji"
expect_patched "$work/stock/Fiji" "an ordinary Fiji can switch to the patched ij.jar"
expect_no_flowj "$work/stock/Fiji" "its FlowJ is replaced by the placeholder"
expect_unmodified "$work/stock/Fiji" "it has no modified files afterwards"
update "$work/stock/Fiji"
expect_no_flowj "$work/stock/Fiji" "a second update does not bring FlowJ back"
