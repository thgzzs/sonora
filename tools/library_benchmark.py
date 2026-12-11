"""Measure large-library scrolling, real-file rescans and clocked desktop playback on Linux."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import statistics
import tempfile
import time
from pathlib import Path

from PySide6.QtWidgets import QApplication

from benchmark import rss, search
from stoctave import playback
from stoctave.app import Window
from stoctave.library import Catalog, scan
from stoctave.playback import AudioEngine, Gst


def timing(samples):
    return {"p50_ms": round(statistics.median(samples), 2),
            "p95_ms": round(statistics.quantiles(samples, n=20, method="inclusive")[18], 2)}


def scroll(window, app):
    window.navigate("Songs")
    app.processEvents()
    table = window.active_table
    bar = table.verticalScrollBar()
    durations = []
    for index in range(1, 41):
        start = time.perf_counter()
        bar.setValue(bar.maximum() * ((index * 7) % 41) // 40)
        app.processEvents()
        table.viewport().grab()
        durations.append((time.perf_counter() - start) * 1000)
    return timing(durations)


def observe(app, seconds, window):
    start_cpu = time.process_time()
    last_progress = time.monotonic()
    end = last_progress + seconds
    memory = []
    last = 0
    wraps = 0
    transitions = 0
    longest_stall = 0
    previous_track = window.current.id if window.current else None
    while time.monotonic() < end:
        app.processEvents()
        memory.append(rss(os.getpid()))
        wraps += window.position + 500 < last and window.is_playing
        track = window.current.id if window.current else None
        now = time.monotonic()
        if track != previous_track:
            transitions += 1
        if window.position != last or track != previous_track:
            last_progress = now
        elif track is not None:
            longest_stall = max(longest_stall, now - last_progress)
        previous_track = track
        last = window.position
        time.sleep(.05)
    return {"cpu_ms": round((time.process_time() - start_cpu) * 1000, 1),
            "median_mib": round(statistics.median(memory), 1), "track_restarts": wraps,
            "track_changes": transitions, "max_no_progress_ms": round(longest_stall * 1000), "seconds": seconds}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--also", action="append", type=Path, default=[], help="Add another audio fixture to the corpus")
    parser.add_argument("--rows", type=int, default=100_000)
    parser.add_argument("--files", type=int, default=500)
    parser.add_argument("--play-seconds", type=int, default=32)
    args = parser.parse_args()
    sources = [source.resolve(strict=True) for source in [args.fixture, *args.also]]
    if args.files < max(2, len(sources)) or args.play_seconds < 1:
        parser.error("Supply at least two files, at least one copy per fixture and a positive playback duration.")
    app = QApplication([])
    app.setStyle("Fusion")
    Gst.init(None)
    with tempfile.TemporaryDirectory(prefix="sonora-bench-") as name:
        root = Path(name)
        results = {"search": search(root / "synthetic", args.rows),
                   "media": {"fixtures": len(sources), "extensions": sorted({source.suffix for source in sources})}}
        catalog = Catalog(root / "synthetic")
        widget = Window(catalog, AudioEngine(Gst.ElementFactory.make("fakesink")))
        widget.resize(1280, 800)
        widget.show()
        results["scroll_redraw"] = scroll(widget, app)
        storage = root / "music"
        storage.mkdir()
        sample_paths = []
        for index in range(args.files):
            source = sources[index % len(sources)]
            destination = storage / f"song{index:05d}{source.suffix}"
            shutil.copyfile(source, destination)
            if index < max(2, len(sources)):
                sample_paths.append(destination)
        music = Catalog(root / "real_files")
        for name in ("import", "rescan"):
            start = time.perf_counter()
            counts = scan(music, [str(storage)], playback, lambda *_: None, lambda: False)[:3]
            elapsed = time.perf_counter() - start
            assert not counts[2] and counts[0] + counts[1] == args.files
            results[name] = {"files": args.files, "seconds": round(elapsed, 3),
                             "files_per_second": round(args.files / elapsed, 1)}
        widget.close()
        app.processEvents()
        sink = Gst.ElementFactory.make("fakesink")
        sink.set_property("sync", True)
        widget = Window(music, AudioEngine(sink))
        widget.resize(1280, 800)
        widget.show()
        results["idle"] = observe(app, 5, widget)
        widget.play_collection([music.file_track_ids(str(path))[0] for path in sample_paths])
        widget.queue.repeat = 1
        widget.prepare_following()
        results["playback"] = observe(app, args.play_seconds, widget)
        assert widget.is_playing, widget.notice
        widget.close()
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
