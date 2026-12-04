"""Offline file-edit and loudness integration regressions."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from mutagen.flac import FLAC
from mutagen.oggvorbis import OggVorbis

from sonora import playback
from sonora.library import Catalog, scan
from sonora.loudness import analyze
from sonora.playback import Gst
from sonora.tags import apply_tags, prepare_tags, validate_tags


@unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg generates the source recordings")
class AudioToolsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.first = self.root / "First.flac"
        self.second = self.root / "Second.flac"
        for db, path in ((0, self.first), (-6, self.second)):
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "sine=frequency=440:sample_rate=44100:duration=0.8", "-af", f"volume={db}dB",
                            "-metadata", "album=Test album", "-metadata", "comment=Unrelated metadata preserved",
                            "-c:a", "flac", str(path)], check=True)
            metadata = FLAC(path)
            metadata["comment"] = ["Unrelated metadata preserved"]
            metadata.save()

    def test_tag_preview_atomic_write_and_late_conflict(self):
        selected = validate_tags({"artist": "One; Two", "date": "2026"})
        paths = [str(self.first), str(self.second)]
        edits, errors, canceled = prepare_tags(paths, selected, lambda: False, lambda *_: None)
        self.assertEqual((len(edits), errors, canceled), (2, [], False))
        self.assertEqual(edits[0].changes[0], ("artist", (), ("One", "Two")))
        self.assertNotIn("artist", FLAC(self.first))
        changed = FLAC(self.second)
        changed["artist"] = ["External change"]
        changed.save()
        updated, errors, canceled = apply_tags(edits, lambda: False, lambda *_: None)
        self.assertEqual(updated, [str(self.first)])
        self.assertFalse(canceled)
        self.assertIn("changed after the preview", errors[0])
        self.assertEqual(FLAC(self.first)["artist"], ["One", "Two"])
        self.assertEqual(FLAC(self.first)["comment"], ["Unrelated metadata preserved"])
        self.assertEqual(FLAC(self.second)["artist"], ["External change"])
        self.assertFalse(list(self.root.glob(".sonora-tags-*")))
        with self.assertRaises(ValueError):
            validate_tags({"tracknumber": "13/12"})

    def test_track_and_album_gain_use_measured_audio_and_cache(self):
        Gst.init(None)
        if not Gst.ElementFactory.find("rganalysis"):
            self.skipTest("ReplayGain plug-in unavailable")
        catalog = Catalog(self.root / "state")
        scan(catalog, [str(self.first), str(self.second)], playback, lambda *_: None, lambda: False)
        tracks = catalog.tracks()
        self.assertEqual(analyze(catalog, tracks, True, lambda: False, lambda *_: None), (2, 0, [], False))
        first, second = [catalog.replaygain(track.id) for track in tracks]
        self.assertAlmostEqual(second[0] - first[0], 6, delta=.3)
        self.assertAlmostEqual(second[1] / first[1], .5, delta=.02)
        self.assertEqual(first[2:], second[2:])
        self.assertAlmostEqual(first[3], first[1], delta=.001)
        self.assertEqual(analyze(catalog, tracks, True, lambda: False, lambda *_: None), (0, 2, [], False))
        self.assertNotIn("replaygain_track_gain", FLAC(self.first))

    def test_vorbis_replaygain_preserves_audio_and_other_tags(self):
        target = self.root / "ReplayGain.ogg"
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(self.first), "-c:a", "libvorbis", str(target)], check=True)
        media = OggVorbis(target)
        media["comment"] = ["Keep this editorial note"]
        media.save()
        decode = ["ffmpeg", "-v", "error", "-i", str(target), "-f", "s16le", "-"]
        pcm = subprocess.check_output(decode)
        changes = {"replaygain_track_gain": ("-5.00 dB",), "replaygain_track_peak": ("0.6",)}
        edits, errors, canceled = prepare_tags([str(target)], changes, lambda: False, lambda *_: None)
        self.assertEqual((len(edits), errors, canceled), (1, [], False))
        self.assertNotIn("replaygain_track_gain", OggVorbis(target))
        self.assertEqual(apply_tags(edits, lambda: False, lambda *_: None), ([str(target)], [], False))
        self.assertEqual(OggVorbis(target)["replaygain_track_gain"], ["-5.00 dB"])
        self.assertEqual(OggVorbis(target)["comment"], ["Keep this editorial note"])
        self.assertEqual(subprocess.check_output(decode), pcm)
