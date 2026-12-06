#!/usr/bin/env bash
# Build shared FFmpeg DLLs for the existing Windows gst-libav plug-in.
set -euo pipefail

version=9.1
revision=74e4393595cf2b5857f0da925c4e0dd74ea306e5
prefix=$(realpath -m "$1")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# The full MSYS2 installation supplies the fixture encoder and the reference list
# of audio decoders. Its FFmpeg DLLs are never copied into the audio-only bundle.
installed=$(pacman -Q "${MINGW_PACKAGE_PREFIX:?Use the MSYS2 UCRT64 shell}-ffmpeg" | awk '{print $2}')
if [[ "${installed%-*}" != "$version" ]]; then
    printf 'FFmpeg ABI baseline changed (%s); update the pinned source and rerun codec checks.\n' "$installed" >&2
    exit 1
fi
decoders=$(ffmpeg -hide_banner -decoders | awk 'length($1)==6 && substr($1,1,1)=="A" && $2!="=" {print $2}' | paste -sd, -)
[[ -n "$decoders" ]]
# These installed decoder display names differ from their configure symbols.
decoders+=,adpcm_g722,adpcm_g726,ra_144,ra_288

git -C "$work" init --quiet
git -C "$work" fetch --quiet --depth=1 https://github.com/FFmpeg/FFmpeg.git "refs/tags/n$version"
[[ $(git -C "$work" rev-parse 'FETCH_HEAD^{commit}') == "$revision" ]]
git -C "$work" checkout --quiet --detach "$revision"
cd "$work"

options=(
    "--prefix=$prefix" --target-os=mingw32 --arch=x86_64 --enable-shared --disable-static
    --disable-autodetect --disable-debug --disable-doc --disable-programs --disable-network
    --disable-everything --disable-avdevice --enable-version3
    --enable-libgsm --enable-libopencore-amrnb --enable-libopencore-amrwb --enable-libopus
    --enable-libvorbis --enable-libspeex --enable-liblc3
    "--enable-decoder=$decoders" --enable-parsers
    --enable-demuxer=aac,ac3,aiff,ape,asf,asf_o,au,caf,dsf,iff,flac,matroska,mov,mp3,mpc,mpc8,ogg,tta,wav,wv,eac3,dts,dtshd,truehd,mlp,loas,flv,rm
    --enable-protocol=file,pipe --enable-filter=abuffer,abuffersink,aformat,anull,aresample
)
./configure "${options[@]}"
make -j"$(nproc)" > "$work/build.log" 2>&1 || { tail -100 "$work/build.log"; exit 1; }
make install > "$work/install.log" 2>&1 || { tail -100 "$work/install.log"; exit 1; }

mkdir -p "$prefix/share/sonora-ffmpeg"
cp COPYING.LGPLv2.1 COPYING.LGPLv3 LICENSE.md "$prefix/share/sonora-ffmpeg/"
{
    printf 'FFmpeg %s source: https://github.com/FFmpeg/FFmpeg/tree/%s\n' "$version" "$revision"
    printf 'MSYS2 codec reference: %s\n' "$installed"
    printf './configure'
    printf ' %q' "${options[@]}"
    printf '\nBuild script: https://github.com/thgzzs/sonora/blob/roadmap/playback-library/packaging/build-audio-ffmpeg.sh\n'
} > "$prefix/share/sonora-ffmpeg/SOURCE.txt"
