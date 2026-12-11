#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
    echo 'Usage: compact-windows.sh INPUT.zip OUTPUT.7z' >&2
    exit 2
fi

original=$(realpath -- "$1")
output=$(realpath -- "$2")
if [[ "$output" != *.7z || -e "$output" ]]; then
    echo 'Choose a new output path ending in .7z.' >&2
    exit 2
fi

if ! archiver=$(command -v 7zz || command -v 7z); then
    echo 'Install the 7-Zip command-line tool to build the compact archive.' >&2
    exit 1
fi

stage=$(mktemp -d -- "$(dirname -- "$output")/.stoctave-archive.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
mkdir "$stage/source" "$stage/roundtrip"
unzip -q "$original" -d "$stage/source"
test -f "$stage/source/Stoctave/Stoctave.exe"
(
    cd "$stage/source"
    "$archiver" a -t7z -mx=9 -mmt=2 -md=32m -ms=on -mqs=on -bd "$stage/windows.7z" Stoctave
)
"$archiver" x -y -bd "-o$stage/roundtrip" "$stage/windows.7z"
diff -qr "$stage/source" "$stage/roundtrip"
mv -- "$stage/windows.7z" "$output"
wc -c -- "$original" "$output"
