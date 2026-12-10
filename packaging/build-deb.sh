#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
out=${1:-"$root/dist"}
mkdir -p "$out"
version=$(sed -n 's/^version = "\([^"]*\)"$/\1/p' "$root/pyproject.toml")
[ -n "$version" ]
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT HUP INT TERM

install -d "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/lib/python3/dist-packages/sonora" \
    "$stage/usr/share/applications" "$stage/usr/share/icons/hicolor/256x256/apps" "$stage/usr/share/doc/sonora"
install -m 0644 "$root"/src/sonora/*.py "$stage/usr/lib/python3/dist-packages/sonora/"
printf '%s\n' "$version" > "$stage/usr/lib/python3/dist-packages/sonora/version.txt"
install -m 0644 "$root/src/sonora/sonora.png" "$stage/usr/lib/python3/dist-packages/sonora/"
install -d "$stage/usr/lib/python3/dist-packages/sonora/fonts"
install -m 0644 "$root"/src/sonora/fonts/* "$stage/usr/lib/python3/dist-packages/sonora/fonts/"
install -m 0644 "$root/src/sonora/sonora.png" "$stage/usr/share/icons/hicolor/256x256/apps/"
install -m 0644 "$root/packaging/sonora.desktop" "$stage/usr/share/applications/"
install -m 0644 "$root/LICENSE" "$stage/usr/share/doc/sonora/"
install -m 0644 "$root/packaging/copyright" "$stage/usr/share/doc/sonora/"
cat > "$stage/usr/bin/sonora" <<'LAUNCHER'
#!/bin/sh
exec /usr/bin/python3 -m sonora "$@"
LAUNCHER
chmod 0755 "$stage/usr/bin/sonora"
ln -s sonora "$stage/usr/bin/stoctave"
cat > "$stage/DEBIAN/control" <<CONTROL
Package: sonora
Version: $version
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
    desktop-file-validate "$stage/usr/share/applications/sonora.desktop"
fi
if [ -n "${SOURCE_DATE_EPOCH:-}" ]; then
    find "$stage" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
fi
dpkg-deb --root-owner-group --build "$stage" "$out/sonora_${version}_all.deb"
