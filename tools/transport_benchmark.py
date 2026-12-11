"""Measure the desktop play/pause handler with a clocked software sink."""
from __future__ import annotations

import argparse
import json
import statistics
import tempfile
import time
from pathlib import Path

from PySide6.QtWidgets import QApplication

from stoctave import playback
from stoctave.app import Window
from stoctave.library import Catalog, scan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path, help="A local recording at least three seconds long")
    args = parser.parse_args()
    source = args.audio.resolve(strict=True)
    app = QApplication([])
    app.setStyle("Fusion")
    with tempfile.TemporaryDirectory() as temp:
        catalog = Catalog(temp)
        scan(catalog, [str(source)], playback, lambda *_: None, lambda: False)
        tracks = catalog.tracks(limit=1)
        if not tracks or tracks[0].duration < 3000:
            raise ValueError("Use a supported recording at least three seconds long.")
        sink = playback.Gst.ElementFactory.make("fakesink")
        sink.set_property("sync", True)
        window = Window(catalog, playback.AudioEngine(sink))
        window.show()
        window.navigate("Songs")
        try:
            window.play_collection([tracks[0].id])
            deadline = time.monotonic() + 5
            while window.position < 200 and time.monotonic() < deadline:
                app.processEvents()
                time.sleep(.01)
            if window.position < 200 or not window.is_playing:
                raise RuntimeError("Playback did not start.")
            samples = []
            for index in range(80):
                started = time.perf_counter()
                window.toggle_play()
                samples.append((time.perf_counter() - started) * 1000)
                if window.is_playing != bool(index % 2):
                    raise RuntimeError("Play/pause did not reach the requested state.")
                app.processEvents()
                time.sleep(.024)
            report = dict(samples=len(samples), median_ms=round(statistics.median(samples), 2),
                          p95_ms=round(statistics.quantiles(samples, n=20)[18], 2), position=window.position)
        finally:
            window.close()
            app.processEvents()
        print(json.dumps(report))


if __name__ == "__main__":
    main()
