"""Real directory notifications plus deterministic scanner coverage."""
import os
import shutil
import tempfile
import time
import unittest
import wave
from pathlib import Path
from threading import Event

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication

from stoctave import playback
from stoctave.app import Window
from stoctave.library import Catalog, OFFLINE, scan
from stoctave.playback import AudioEngine, Gst


def recording(file):
    with wave.open(str(file), "wb") as audio:
        audio.setparams((1, 2, 8000, 0, "NONE", ""))
        audio.writeframes(bytes(16000))


class FolderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        Gst.init(None)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "music"
        self.root.mkdir()
        self.db = Catalog(self.root.parent / "data")

    def wait(self, ready):
        end = time.monotonic() + 10
        while time.monotonic() < end:
            self.app.processEvents()
            if ready():
                return
            time.sleep(.02)
        self.fail("Timed out waiting for folder update")

    def test_nested_events_rename_maintenance_and_unwatch(self):
        window = Window(self.db, AudioEngine(Gst.ElementFactory.make("fakesink")))
        release = Event()
        try:
            window.add_root(str(self.root))
            self.wait(lambda: window.scan_thread is None)
            self.assertIn(self.root, set(map(Path, window.folders.watcher.directories())))
            album = self.root / "Artist" / "Album"
            album.mkdir(parents=True)
            song = album / "first.wav"
            recording(song)
            recording(album / "second.wav")
            self.wait(lambda: window.scan_thread is None and len(self.db.tracks()) == 2)
            key, = self.db.file_track_ids(str(song))
            self.db.rate(key, 5)
            window.run_library_job(lambda *_: release.wait(8), "Busy", lambda _: None)
            moved = song.rename(album / "renamed.wav")
            self.wait(lambda: window.folders.pending and not window.folders.debounce.isActive())
            release.set()
            self.wait(lambda: window.scan_thread is None and self.db.file_track_ids(str(moved)))
            self.assertEqual(self.db.file_track_ids(str(moved)), [key])
            self.assertEqual(self.db.track(key).rating, 5)
            self.assertEqual(self.db.query("SELECT count(*) FROM tracks"), [(2,)])
            moved.unlink()
            self.wait(lambda: window.scan_thread is None and self.db.track(key).missing)
            window.folders.schedule(str(album))
            self.db.write("DELETE FROM roots")
            window.refresh_roots()
            self.assertFalse(window.folders.watcher.directories())
            self.assertFalse(window.folders.pending)
        finally:
            release.set()
            window.quit_player()
            self.wait(lambda: window.closed)

    def test_fallback_recovers_a_detached_root_and_retains_ids(self):
        recording(self.root / "detached.wav")
        window = Window(self.db, AudioEngine(Gst.ElementFactory.make("fakesink")))
        try:
            window.add_root(str(self.root))
            self.wait(lambda: window.scan_thread is None)
            track, = self.db.tracks()
            window.folders.watcher.removePath(str(self.root))
            away = self.root.rename(self.root.with_name("detached"))
            window.folders.recover()
            self.wait(lambda: window.scan_thread is None)
            self.assertEqual(self.db.track(track.id).missing, OFFLINE)
            away.rename(self.root)
            window.folders.recover()
            self.wait(lambda: window.scan_thread is None)
            self.assertEqual(self.db.track(track.id).missing, 0)
            self.assertIn(self.root, set(map(Path, window.folders.watcher.directories())))
        finally:
            window.quit_player()
            self.wait(lambda: window.closed)

    def test_event_skips_known_siblings_and_full_scan_recovers_offline_root(self):
        def run(**kwargs):
            return scan(self.db, [self.root], playback, lambda *_: None, lambda: False, **kwargs)
        self.db.write("INSERT INTO roots VALUES (?)", (str(self.root),))
        sibling = self.root / "Sibling"
        sibling.mkdir()
        recording(sibling / "one.wav")
        self.assertEqual(run()[:3], (1, 0, 0))
        new = self.root / "New"
        new.mkdir()
        shutil.copyfile(sibling / "one.wav", new / "two.wav")
        registered = []
        self.assertEqual(run(targeted=True, watched=[self.root, sibling], roots={self.root},
                                 register=registered.extend)[:3], (1, 0, 0))
        self.assertEqual(registered, [new])
        old = self.root.rename(self.root.with_name("away"))
        self.assertEqual(run()[2], 1)
        self.assertEqual(self.db.query("SELECT DISTINCT missing FROM tracks"), [(OFFLINE,)])
        old.rename(self.root)
        self.assertEqual(run()[:3], (0, 2, 0))
        self.assertEqual(len(self.db.tracks()), 2)
