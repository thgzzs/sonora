"""Measure offline startup, library scrolling and actual software audio on Linux or Windows."""
from __future__ import annotations

import argparse
import faulthandler
import json
import os
import statistics
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from time import perf_counter, sleep

STARTED = perf_counter()


def resident_mib():
    if sys.platform != "win32":
        from benchmark import rss

        return rss(os.getpid())
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("bytes", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (field, ctypes.c_size_t) for field in ("peak", "resident", "peak_paged", "paged",
                                                 "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile")]

    values = Counters()
    kernel = ctypes.WinDLL("kernel32")
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    query = kernel.K32GetProcessMemoryInfo
    query.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    if not query(kernel.GetCurrentProcess(), ctypes.byref(values), ctypes.sizeof(values)):
        raise OSError("Could not measure Windows process memory")
    return values.resident / (1024 * 1024)


def first_audio(engine, sink, load):
    started = perf_counter()
    try:
        if not load():
            raise RuntimeError("Could not start the benchmark audio source")
        while perf_counter() - started < 8:
            for event, value in engine.poll():
                if event == "error":
                    raise RuntimeError(value)
            if sink.get_property("last-sample") is not None:
                return round((perf_counter() - started) * 1000, 2)
            sleep(.002)
        raise RuntimeError("The first audio buffer did not reach the software sink")
    finally:
        engine.stop()


def main():
    from PySide6.QtWidgets import QApplication
    from benchmark import search
    from library_benchmark import scroll
    from stoctave.app import Window
    from stoctave.library import Catalog
    from stoctave.playback import AudioEngine, Gst

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("fixture", type=Path)
    cli.add_argument("--rows", type=int, default=100_000)
    cli.add_argument("--package", type=Path)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    faulthandler.dump_traceback_later(90, exit=True)
    fixture = args.fixture.resolve(strict=True)

    class AudioFixture(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Content-Type", "audio/" + fixture.suffix.lstrip("."))
            self.end_headers()
            try:
                self.wfile.write(data)
            except OSError:
                return

    app = QApplication([])
    Gst.init(None)
    result = {"platform": sys.platform}
    if args.package:
        result["package_bytes"] = args.package.stat().st_size
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        sink = Gst.ElementFactory.make("fakesink")
        engine = AudioEngine(sink)
        window = Window(Catalog(root / "empty"), engine)
        window.show()
        app.processEvents()
        result["offline_first_paint_ms"] = round((perf_counter() - STARTED) * 1000, 2)
        idle = []
        for _ in range(8):
            app.processEvents()
            idle.append(resident_mib())
            sleep(.05)
        result["idle_mib"] = round(statistics.median(idle), 2)
        print("Measured offline first paint and idle memory.", file=sys.stderr, flush=True)
        data = fixture.read_bytes()
        url_samples = []
        local = []
        with ThreadingHTTPServer(("127.0.0.1", 0), AudioFixture) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            url = f"http://127.0.0.1:{server.server_port}/fixture{fixture.suffix}"
            for _ in range(5):
                local.append(first_audio(engine, sink, lambda: engine.load(fixture)))
                url_samples.append(first_audio(engine, sink, lambda: engine.load_network(url)))
            server.shutdown()
            worker.join()
        result["first_audio_ms"] = {"local": statistics.median(local), "loopback_http": statistics.median(url_samples)}
        print("Measured local and loopback audio.", file=sys.stderr, flush=True)
        window.quit_player()
        app.processEvents()
        result["search"] = search(root / "large", args.rows)
        window = Window(Catalog(root / "large"), AudioEngine(Gst.ElementFactory.make("fakesink")))
        window.resize(1280, 800)
        window.show()
        result["scroll_redraw"] = scroll(window, app)
        window.quit_player()
        app.processEvents()
    body = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(body + "\n", encoding="utf-8")
    print(body)
    faulthandler.cancel_dump_traceback_later()


if __name__ == "__main__":
    main()
