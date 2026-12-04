"""Capture Sonora's actual Qt window with generated reference recordings."""
from __future__ import annotations

import argparse
import tempfile
import time
from pathlib import Path

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from sonora.app import Window
from sonora.library import Catalog
from sonora.playback import AudioEngine, Gst


def until(test):
    end = time.monotonic() + 65
    while time.monotonic() < end:
        if test():
            return
        QApplication.processEvents()
        time.sleep(.04)
    raise RuntimeError("Timed out waiting for the screenshot workflow.")


def capture(window, destination):
    QTest.qWait(250)
    if not window.grab().save(str(destination)):
        raise OSError(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    destination = args.output.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    app.setStyle("Fusion")
    Gst.init(None)
    with tempfile.TemporaryDirectory() as directory:
        db = Catalog(directory)
        sink = Gst.ElementFactory.make("fakesink")
        sink.set_property("sync", True)
        window = Window(db, AudioEngine(sink))
        window.resize(1440, 900)
        window.show()
        capture(window, destination / "sonora-first-launch.png")
        window.import_paths([str(args.fixtures.resolve())])
        until(lambda: window.scan_thread is None and len(db.tracks()) > 0)
        tracks = db.tracks(group=("album", ("After the Rain", "Iona Grey")), sort="album")
        playlist_key = None
        for name, ids in (
            ("Late hours", [track.id for track in db.tracks(sort="artist", limit=8)]),
            ("Studio references", [track.id for track in db.tracks(limit=6)]),
        ):
            key = db.write("INSERT INTO playlists(name) VALUES (?)", (name,))
            db.playlist_add(key, ids)
            if playlist_key is None:
                playlist_key = key
        for track in db.tracks(sort="added", limit=7):
            db.mark_played(track.id)
        window.play_collection([track.id for track in tracks])
        until(lambda: window.position > 700)
        until(lambda: any(window.seekbar.peaks))
        window.toggle_favorite(window.current.id)
        db.mark_played(window.current.id)
        window.seekbar.setValue(5650)
        window.notify("")
        window.render()
        capture(window, destination / "sonora-library.png")
        window.navigate("Track", window.current.id)
        capture(window, destination / "sonora-track.png")
        window.navigate("Playlist", playlist_key)
        capture(window, destination / "sonora-playlist.png")
        window.navigate("Album", ("After the Rain", "Iona Grey"))
        window.show_inspector("Queue")
        capture(window, destination / "sonora-album-queue.png")
        window.resize(900, 650)
        window.navigate("Songs")
        capture(window, destination / "sonora-compact.png")
        window.resize(480, 840)
        window.navigate("Albums")
        capture(window, destination / "sonora-portrait.png")
        window.resize(1680, 940)
        window.settings.update(theme="Light", scale=115)
        window.build()
        window.navigate("Home")
        capture(window, destination / "sonora-light.png")
        window.close()


if __name__ == "__main__":
    main()
