"""Compare the packaged GStreamer audio decoders to the full build environment."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from stoctave.playback import AudioEngine, Gst


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    Gst.init(None)
    plugin = Gst.Registry.get().find_plugin("libav")
    if plugin is None or plugin.load() is None:
        raise RuntimeError("Could not load GStreamer's FFmpeg plug-in.")
    audio = set()
    for feature in Gst.Registry.get().get_feature_list_by_plugin("libav"):
        if isinstance(feature, Gst.ElementFactory):
            kind = (feature.get_metadata("klass") or "").split("/")
            if "Audio" in kind and "Decoder" in kind:
                audio.add(feature.get_name())
    if not audio or not AudioEngine.supports("avdec_alac"):
        raise RuntimeError("The FFmpeg audio decoder registry is incomplete.")
    if args.record:
        args.reference.write_text(json.dumps(sorted(audio), indent=2) + "\n", encoding="utf-8")
    else:
        reference = set(json.loads(args.reference.read_text(encoding="utf-8")))
        missing = reference - audio
        if missing:
            raise RuntimeError(f"Missing FFmpeg audio decoder factories: {', '.join(sorted(missing))}")
        print(f"Retained all {len(reference)} reference FFmpeg audio decoder factories; packaged: {len(audio)}")


if __name__ == "__main__":
    main()
