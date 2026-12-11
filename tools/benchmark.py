"""Measure startup, resident memory, software-sink playback and indexed search on Linux."""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path

from stoctave.library import Catalog


def rss(pid):
    for line in Path(f"/proc/{pid}/status").read_text().splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) / 1024
    return 0.0


def desktop(path):
    from PySide6.QtWidgets import QApplication
    from stoctave.app import Window
    from stoctave.playback import AudioEngine
    application = QApplication([])
    application.setStyle("Fusion")
    window = Window(Catalog(path), AudioEngine())
    window.show()
    application.processEvents()
    print("ready", flush=True)
    time.sleep(.3)
    print(f"{rss(os.getpid()):.1f}", flush=True)
    window.close()


def search(path, count):
    catalog = Catalog(path)
    with closing(catalog.connect()) as db, db:
        db.executemany("""INSERT INTO tracks(path,mtime,size,title,artist,album,album_artist,genre,year,
            disc,number,duration,codec,rate,depth,channels,bitrate,artwork,added)
            VALUES (?,1,1,?,?,?,'','Jazz','2026',1,?,200000,'FLAC',96000,24,2,1000000,'',1)""", (
            (f"/music/{i}.flac", f"Recording {i:06}", f"Artist {i % 700}", f"Album {i // 10}", i % 10 + 1)
            for i in range(count)
        ))
    search_times = []
    for i in range(31):
        started = time.perf_counter()
        hits = catalog.tracks(search=f"{(max(0, count-1)-i):06}", limit=200)
        if count > 31:
            assert len(hits) == 1
        search_times.append((time.perf_counter() - started) * 1000)
    return {"rows": count, "fts": catalog.fts, "median_ms": round(statistics.median(search_times), 2),
            "p95_ms": round(sorted(search_times)[int(len(search_times) * .95)], 2)}


def audio(path, alsa=False):
    from stoctave.playback import AudioEngine, Gst
    Gst.init(None)
    sink = Gst.ElementFactory.make("alsasink" if alsa else "fakesink")
    if sink is None:
        raise RuntimeError("Requested sink unavailable")
    sink.set_property("sync", True)
    engine = AudioEngine(sink)
    engine.load(path)
    expiry = time.monotonic() + 60
    announced = False
    try:
        while time.monotonic() < expiry:
            for event, message in engine.poll():
                if event == "error":
                    raise RuntimeError(message)
                if event == "ended":
                    print("complete", flush=True)
                    return
            if not announced and engine.position() > 250:
                print("playing", flush=True)
                announced = True
            time.sleep(.08)
        raise RuntimeError("Playback timed out")
    finally:
        engine.close()


def measure_audio(command, marker=None):
    started = time.perf_counter()
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    samples = []
    while True:
        finished, status, used = os.wait4(process.pid, os.WNOHANG)
        if finished:
            process.returncode = os.waitstatus_to_exitcode(status)
            break
        try:
            value = rss(process.pid)
            if value > 1:
                samples.append(value)
        except (FileNotFoundError, ProcessLookupError):
            pass
        if time.perf_counter() - started > 65:
            process.terminate()
            process.communicate(timeout=5)
            raise RuntimeError("The software playback process did not exit.")
        time.sleep(.01)
    stdout, stderr = process.communicate()
    if process.returncode or marker and marker not in stdout + stderr or "Error opening output stream" in stderr:
        raise RuntimeError(stderr or stdout or process.returncode)
    return dict(seconds=round(time.perf_counter() - started, 2), peak_mib=round(used.ru_maxrss / 1024, 1),
                cpu_ms=round((used.ru_utime + used.ru_stime) * 1000, 1),
                steady_mib=round(statistics.median(samples[len(samples) // 2:]), 1) if samples else None)



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", default=100_000, type=int)
    parser.add_argument("--desktop-child", type=Path)
    parser.add_argument("--audio-child", type=Path)
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--alsa", action="store_true")
    parser.add_argument("--audio-only", action="store_true", help="Skip the Qt and catalog benchmarks")
    parser.add_argument("--audacious", type=Path)
    options = parser.parse_args()
    if options.desktop_child:
        desktop(options.desktop_child)
        return
    if options.audio_child:
        audio(options.audio_child, options.alsa)
        return
    result = {}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        samples = []
        for i in range(0 if options.audio_only else 7):
            started = time.perf_counter()
            command = [sys.executable, __file__, "--desktop-child", str(root / str(i))]
            with subprocess.Popen(command, stdout=subprocess.PIPE, text=True) as process:
                if process.stdout.readline().strip() != "ready":
                    raise RuntimeError("Application did not show its window")
                elapsed = (time.perf_counter() - started) * 1000
                memory = float(process.stdout.readline())
                samples.append((elapsed, memory))
                if process.wait():
                    raise RuntimeError("Application failed after opening")
        if samples:
            result["desktop"] = dict(median_ms=round(statistics.median(entry[0] for entry in samples), 1),
                                     median_mib=round(statistics.median(entry[1] for entry in samples), 1),
                                     runs=len(samples))
            result["search"] = search(root / "search", options.rows)
        if options.audio:
            command = [sys.executable, __file__, "--audio-child", str(options.audio)]
            if options.alsa:
                command.append("--alsa")
            result["audio"] = measure_audio(command, "complete")
        if options.audio and options.audacious:
            result["audacious"] = measure_audio([str(options.audacious), "-H", "-V", "-q", str(options.audio)], "Setup output")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
