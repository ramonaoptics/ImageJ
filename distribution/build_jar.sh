#!/bin/bash
# Build the patched ij.jar.
#
# usage: build_jar.sh <Fiji directory> <version> <new output directory>
#
# Starts from the ij.jar inside the given Fiji and replaces only the classes
# whose source differs from the matching upstream tag, so that everything else
# stays exactly what the Fiji developers ship. Needs JDK 11, the last one able
# to target the Java 6 class format used by ImageJ 1.x.
set -euo pipefail

fiji=$(realpath "$1")
version=$2
mkdir "$3"
out=$(realpath "$3")
cd "$(dirname "$0")/.."

base=$(sed -n 's/.* VERSION = "\(.*\)";.*/\1/p' ij/ImageJ.java)
stock="$fiji/jars/ij-$base.jar"

if [[ "$version" != "$base-ramona."* ]]; then
  echo "error: version $version does not match the source, ImageJ $base" >&2
  exit 1
fi
if [[ ! -f "$stock" ]]; then
  echo "error: this Fiji does not ship ImageJ $base, it has:" >&2
  ls "$fiji"/jars/ij-1.*.jar >&2
  echo "Move the patches to that version, see distribution/README.md" >&2
  exit 1
fi
if [[ -n "$(git diff --name-only --diff-filter=DR "v$base" -- ij)" ]]; then
  echo "error: the patches delete source files, which this script cannot handle" >&2
  exit 1
fi

mapfile -t sources < <(git diff --name-only --diff-filter=AM "v$base" -- 'ij/*.java')
echo "Patched sources:"
printf '  %s\n' "${sources[@]}"

mkdir "$out/classes"
javac --release 6 -nowarn -Xlint:-options -d "$out/classes" -cp "$stock" "${sources[@]}"

jar="$out/ij-$version.jar"
cp "$stock" "$jar"
printf 'Implementation-Version: %s\nImplementation-Build: %s\n' \
  "$version" "$(git rev-parse HEAD)" > "$out/manifest"
# jar warns about replacing these two attributes, which is the point.
jar ufm "$jar" "$out/manifest" -C "$out/classes" .
unzip -p "$jar" META-INF/MANIFEST.MF | grep "Implementation-Version: $version"
echo "Built $jar"
