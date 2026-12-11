"""CUE indexing and actual bounded PCM playback."""
import shutil
import struct
import tempfile
import time
import unittest
import wave
from pathlib import Path

from stoctave import playback
from stoctave.cue import read_cue
from stoctave.library import Catalog, scan
from stoctave.playback import AudioEngine, Gst


class CueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.audio = self.root / "Album.wav"
        self.first = struct.pack("<h", 1000) * 12800
        self.second = struct.pack("<h", -2000) * 16000
        with wave.open(str(self.audio), "wb") as stream:
            stream.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
            stream.writeframes(self.first + self.second)
        self.cue = self.root / "Album.cue"
        self.sheet = ('''PERFORMER "Test Artist"
TITLE "Indexed Album"
FILE "Album.wav" WAVE
  TRACK 01 AUDIO
    TITLE "Opening"
    INDEX 01 00:00:00
  TRACK 02 AUDIO
    TITLE "Second"
    INDEX 00 00:00:17
    INDEX 01 00:00:20
''')
        self.cue.write_text(self.sheet, encoding="utf-8-sig")

    def catalog(self):
        db = Catalog(self.root / "database")
        result = scan(db, [str(self.cue)], playback, lambda *_: None, lambda: False)
        self.assertEqual(result[2:], (0, []))
        return db

    def test_catalog_and_bounded_audio(self):
        db = self.catalog()
        tracks = db.tracks(group=("album", ("Indexed Album", "Test Artist")), sort="album")
        self.assertEqual([track.title for track in tracks], ["Opening", "Second"])
        self.assertEqual([track.path for track in tracks], [str(self.audio)] * 2)
        playlist = db.write("INSERT INTO playlists(name) VALUES ('CUE playlist')")
        db.playlist_add(playlist, [item.id for item in tracks])
        first, second = tracks
        self.assertEqual((first.segment_end, second.segment_start), (266666666, 266666666))
        self.assertEqual(db.tracks(playlist=playlist), tracks)
        self.assertEqual(db.file_track_ids(str(self.cue)), [track.id for track in tracks])
        scan(db, [str(self.root)], playback, lambda *_: None, lambda: False)
        self.assertEqual(db.tracks(playlist=playlist), tracks)

        Gst.init(None)
        sink = Gst.ElementFactory.make("appsink")
        sink.set_property("sync", False)
        sink.set_property("caps", Gst.Caps.from_string("audio/x-raw,format=S16LE,rate=48000,channels=1"))
        sink.set_property("emit-signals", True)
        engine = AudioEngine(sink)
        self.addCleanup(engine.close)
        pcm = []

        def collect(element):
            buffer = element.emit("pull-sample").get_buffer()
            pcm.append(buffer.extract_dup(0, buffer.get_size()))
            return Gst.FlowReturn.OK

        sink.connect("new-sample", collect)
        for track, expected in zip(tracks, (self.first, self.second)):
            pcm.clear()
            bounds = (track.segment_start, track.segment_end)
            if track.id == first.id:
                self.assertTrue(engine.load(track.path, segment=bounds))
            else:
                self.assertTrue(engine.continue_segment(*bounds))
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline:
                events = engine.poll()
                self.assertFalse([message for kind, message in events if kind == "error"])
                if ("ended", None) in events:
                    break
                time.sleep(.008)
            else:
                self.fail("CUE playback did not reach its track boundary")
            self.assertEqual(b"".join(pcm), expected)

    def test_multifile_and_invalid_source(self):
        copy = self.root / "Other.wav"
        copy.write_bytes(self.audio.read_bytes())
        sheet = self.sheet.replace('  TRACK 02 AUDIO', 'FILE "Other.wav" WAVE\n  TRACK 02 AUDIO').replace("00:00:20", "00:00:00")
        self.cue.write_text(sheet, encoding="utf-16")
        self.assertEqual([track.source for track in read_cue(self.cue).tracks], [self.audio, copy])
        db = self.catalog()
        self.assertEqual([track.path for track in db.tracks(group=("album", ("Indexed Album", "Test Artist")),
                                                           sort="album")], [str(self.audio), str(copy)])
        self.cue.write_text(sheet.replace("Other.wav", "../outside.wav"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "stay within"):
            read_cue(self.cue)

    def test_relink_sheet_and_source_from_another_location(self):
        original, replacement = self.root / "Old", self.root / "New"
        original.mkdir()
        self.cue.rename(original / self.cue.name)
        self.audio.rename(original / self.audio.name)
        db = Catalog(self.root / "database")
        db.write("INSERT INTO roots VALUES (?)", (str(original),))
        scan(db, [str(original)], playback, lambda *_: None, lambda: False)
        ids = db.file_track_ids(str(original / self.cue.name))
        shutil.copytree(original, replacement)
        shutil.rmtree(original)
        self.assertEqual(db.remap_root(original, replacement, lambda: False), (3, 0, False))
        self.assertEqual(db.file_track_ids(str(replacement / self.cue.name)), ids)
        self.assertEqual(db.query("SELECT path FROM roots"), [(str(replacement),)])
