"""Exercise normal Qt controls against GStreamer using an isolated data directory."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from sonora.app import Window
from sonora.library import Catalog
from sonora.playback import AudioEngine, Gst


@unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg creates integration fixtures")
class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication(["Sonora tests"])

    def wait_for(self, condition, timeout=5):
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            if condition():
                return
            QTest.qWait(35)
        self.fail("Timed out waiting for the desktop workflow")

    def test_import_search_play_queue_and_restore(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for title, tone in (("Arctic Light", 200), ("Blue Current", 320)):
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                f"sine=frequency={tone}:sample_rate=48000:duration=5",
                                "-metadata", f"title={title}", "-metadata", "artist=Test ensemble",
                                str(root / f"{title}.flac")], check=True)
            database = Catalog(root / "state")
            Gst.init(None)

            def make_window():
                sink = Gst.ElementFactory.make("fakesink")
                sink.set_property("sync", True)
                window = Window(database, AudioEngine(sink))
                window.show()
                self.addCleanup(window.close)
                return window

            first = make_window()
            first.import_paths([str(root)])
            self.wait_for(lambda: first.scan_thread is None and len(database.tracks()) == 2)
            first.search.setText("curr")
            self.wait_for(lambda: first.active_table is not None and first.selection == ("Search", "curr"))
            row = first.active_table.model().index(0, 1)
            first.active_table.selectRow(0)
            first.active_table.setCurrentIndex(row)
            QTest.keyClick(first.active_table, Qt.Key.Key_Return)
            self.wait_for(lambda: first.current is not None and first.position >= 150)
            self.assertEqual(first.current.title, "Blue Current")
            track_id = first.current.id
            other = database.tracks(search="arct")[0]
            first.enqueue([other.id], next_up=True)
            first.show_inspector("Queue")
            self.assertEqual(first.queue.peek(), other.id)
            key = database.write("INSERT INTO playlists(name) VALUES (?)", ("Local selection",))
            first.add_to_playlist(key, [track_id, other.id])
            first.toggle_favorite(track_id)
            self.assertEqual(database.track(track_id).favorite, 1)
            QTest.mouseClick(first.play_button, Qt.MouseButton.LeftButton)
            self.assertFalse(first.is_playing)
            first.seekbar.setValue(1500)
            self.wait_for(lambda: 1350 <= first.position <= 1650)
            first.next()
            self.wait_for(lambda: first.current.id == other.id and first.position >= 150)
            first.toggle_play()
            first.seekbar.setValue(1900)
            self.wait_for(lambda: 1750 <= first.position <= 2050)
            first.close()
            QTest.qWait(30)

            second = make_window()
            self.assertEqual(second.current.id, other.id)
            self.assertFalse(second.is_playing)
            self.wait_for(lambda: 1750 <= second.position <= 2050 and second.engine.pending_seek is None)
            second.navigate("Playlist", key)
            self.assertEqual(second.active_table.model().rowCount(), 2)
            second.close()
