#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
out=${1:-"$root/dist"}
mkdir -p "$out"
version=$(sed -n 's/^version = "\([^"]*\)"$/\1/p' "$root/pyproject.toml")
[ -n "$version" ]
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT HUP INT TERM

install -d "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/python3/dist-packages/stoctave" \
    "$stage/usr/share/applications" "$stage/usr/share/icons/hicolor/256x256/apps" "$stage/usr/share/doc/stoctave"
install -m 0644 "$root"/src/stoctave/*.py "$stage/usr/lib/python3/dist-packages/stoctave/"
printf '%s\n' "$version" > "$stage/usr/lib/python3/dist-packages/stoctave/version.txt"
install -m 0644 "$root/src/stoctave/stoctave.png" "$stage/usr/lib/python3/dist-packages/stoctave/"
install -d "$stage/usr/lib/python3/dist-packages/stoctave/fonts"
install -m 0644 "$root"/src/stoctave/fonts/* "$stage/usr/lib/python3/dist-packages/stoctave/fonts/"
install -m 0644 "$root/src/stoctave/stoctave.png" "$stage/usr/share/icons/hicolor/256x256/apps/"
install -m 0644 "$root/packaging/stoctave.desktop" "$stage/usr/share/applications/"
install -m 0644 "$root/LICENSE" "$stage/usr/share/doc/stoctave/"
install -m 0644 "$root/packaging/copyright" "$stage/usr/share/doc/stoctave/"
cat > "$stage/usr/bin/stoctave" <<'LAUNCHER'
#!/bin/sh
exec /usr/bin/python3 -m stoctave "$@"
LAUNCHER
chmod 0755 "$stage/usr/bin/stoctave"
cat > "$stage/DEBIAN/control" <<CONTROL
Package: stoctave
Version: $version
Conflicts: sonora
Replaces: sonora
Provides: sonora (= $version)
Section: sound
Priority: optional
Architecture: all
Maintainer: Stoctave contributors
Depends: python3 (>= 3.11), python3-gi, python3-mutagen, python3-pyside6.qtwidgets (>= 6.8), gir1.2-gstreamer-1.0, gir1.2-gst-plugins-base-1.0, gstreamer1.0-plugins-base, gstreamer1.0-plugins-good
Recommends: gstreamer1.0-plugins-bad, gstreamer1.0-libav, gstreamer1.0-pulseaudio | gstreamer1.0-alsa
Description: Stoctave desktop music player for a local library
 Stoctave provides a local SQLite music catalog, artwork-led browsing,
 playlists and native audio playback through GStreamer.
CONTROL
if command -v desktop-file-validate >/dev/null; then
    desktop-file-validate "$stage/usr/share/applications/stoctave.desktop"
fi
if [ -n "${SOURCE_DATE_EPOCH:-}" ]; then
    find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
fi
dpkg-deb --root-owner-group --build "$stage" "$out/stoctave_${version}_all.deb"
