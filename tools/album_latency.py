"""Time local album discovery using only disposable copies of the generated fixtures."""
import argparse
import json
import shutil
import statistics
import tempfile
import time
from pathlib import Path

from PySide6.QtWidgets import QApplication

from stoctave.app import Window
from stoctave.library import Catalog
from stoctave.playback import AudioEngine, Gst


def wait(app, ready, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        app.processEvents()
        if ready():
            return
        time.sleep(.01)
    raise TimeoutError("The expected tracks did not appear in Songs.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path, help="Output directory from tools/fixtures.py")
    parser.add_argument("--trials", type=int, default=7)
    parser.add_argument("--timeout", type=int, default=210, help="Per trial, including a polling interval")
    args = parser.parse_args()
    album = args.fixtures / "After the Rain"
    if not 1 <= args.trials <= 50 or len(list(album.glob("*.flac"))) != 3:
        parser.error("Use the generated fixture collection and 1–50 trials.")
    app = QApplication([])
    app.setStyle("Fusion")
    Gst.init(None)
    sink = Gst.ElementFactory.make("fakesink")
    sink.set_property("sync", True)
    times = []
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory) / "music"
        shutil.copytree(args.fixtures, root)
        db = Catalog(Path(directory) / "data")
        window = Window(db, AudioEngine(sink))
        window.resize(1440, 900)
        window.show()
        try:
            window.add_root(str(root))
            wait(app, lambda: window.scan_thread is None, args.timeout)
            window.navigate("Songs")
            if window.active_table.model().rowCount() != 15:
                raise ValueError("Generate a clean fixture collection with 15 recordings.")
            for trial in range(args.trials):
                shutil.copytree(album, root / f"copy{trial}")
                start = time.monotonic()
                expected = 18 + 3 * trial
                wait(app, lambda: window.scan_thread is None and
                     window.active_table.model().rowCount() == expected, args.timeout)
                window.active_table.viewport().grab()
                times.append(round(1000 * (time.monotonic() - start)))
        finally:
            window.quit_player()
            wait(app, lambda: window.closed, 30)
    print(json.dumps(dict(trials_ms=times, median_ms=statistics.median(times), range_ms=[min(times), max(times)])))


if __name__ == "__main__":
    main()
