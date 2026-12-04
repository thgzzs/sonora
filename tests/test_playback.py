from __future__ import annotations

import shutil
import struct
import subprocess
import tempfile
import time
import unittest
import wave
from pathlib import Path

from sonora import playback
from sonora.library import Catalog, scan
from sonora.playback import AudioEngine, Gst
from sonora.waveform import PEAKS, decode_peaks


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg is used only to generate test files")
class PlaybackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name)
        cls.rate = 96000
        cls.samples = 24000
        cls.pcm = b"".join(struct.pack("<hh", (i % 997) - 400, 400 - (i % 997)) for i in range(cls.samples))
        source = cls.root / "source.wav"
        with wave.open(str(source), "wb") as audio:
            audio.setparams((2, 2, cls.rate, 0, "NONE", "not compressed"))
            audio.writeframes(cls.pcm)
        cls.file = cls.root / "reference.flac"
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(source), "-c:a", "flac",
                        "-metadata", "title=Reference", "-metadata", "artist=Sonora Test",
                        str(cls.file)], check=True)

    def make_engine(self, kind="fakesink", sync=True):
        Gst.init(None)
        sink = Gst.ElementFactory.make(kind)
        sink.set_property("sync", sync)
        engine = AudioEngine(sink)
        self.addCleanup(engine.close)
        return engine, sink

    def until(self, engine, predicate, limit=4):
        events = []
        deadline = time.monotonic() + limit
        while time.monotonic() < deadline:
            events.extend(engine.poll())
            self.assertFalse([value for event, value in events if event == "error"])
            if predicate(events):
                return events
            time.sleep(.008)
        self.fail(f"Timed out awaiting playback condition, saw {events!r}")

    def test_lossless_pcm_reaches_gstreamer_sink(self):
        engine, sink = self.make_engine("appsink", sync=False)
        sink.set_property("caps", Gst.Caps.from_string("audio/x-raw,format=S16LE,rate=96000,channels=2,layout=interleaved"))
        sink.set_property("emit-signals", True)
        chunks = []

        def capture(appsink):
            sample = appsink.emit("pull-sample")
            data = sample.get_buffer()
            chunks.append(data.extract_dup(0, data.get_size()))
            return Gst.FlowReturn.OK

        sink.connect("new-sample", capture)
        self.assertTrue(engine.load(self.file))
        self.until(engine, lambda events: ("ended", None) in events)
        self.assertEqual(b"".join(chunks), self.pcm)

    def test_waveform_retains_silence_and_a_right_only_signal(self):
        Gst.init(None)
        source = self.root / "silence then stereo.wav"
        with wave.open(str(source), "wb") as audio:
            audio.setparams((2, 2, 16000, 0, "NONE", "not compressed"))
            audio.writeframes(bytes(16000 * 4) + struct.pack("<hhhh", 0, 12000, 0, -12000) * 8000)
        peaks = decode_peaks(source, 2000, lambda: False)
        self.assertTrue(peaks)
        self.assertLessEqual(len(peaks), PEAKS)
        self.assertLess(max(peaks[:len(peaks) // 3]), .02)
        self.assertGreater(min(peaks[len(peaks) * 2 // 3: -2]), .7)
        self.assertEqual(decode_peaks(source, 2000, lambda: True), ())

    def test_gapless_handoff_at_sink(self):
        engine, sink = self.make_engine("appsink", sync=True)
        sink.set_property("caps", Gst.Caps.from_string("audio/x-raw,format=S16LE,rate=96000,channels=2,layout=interleaved"))
        sink.set_property("emit-signals", True)
        chunks = []

        def capture(appsink):
            sample = appsink.emit("pull-sample")
            data = sample.get_buffer()
            chunks.append((data.pts, data.duration, data.extract_dup(0, data.get_size())))
            return Gst.FlowReturn.OK

        sink.connect("new-sample", capture)
        engine.load(self.file, playing=False)
        engine.set_following(self.file)
        engine.set_playing(True)
        events = self.until(engine, lambda events: ("ended", None) in events)
        self.assertEqual(events.count(("advance", self.file.as_uri())), 1)
        self.assertEqual(b"".join(chunk[2] for chunk in chunks), self.pcm * 2)

    def test_seek_pause_resume_and_dsp(self):
        engine, _ = self.make_engine()
        self.assertTrue(engine.load(self.file, playing=False, offset=110))
        self.until(engine, lambda _events: 95 <= engine.position() < 170 and engine.pending_seek is None)
        self.assertTrue(engine.seek(50))
        self.until(engine, lambda _events: 45 <= engine.position() < 80)
        engine.set_playing(True)
        self.until(engine, lambda events: ("ended", None) in events)
        if engine.supports("equalizer-10bands") and engine.supports("audiopanorama"):
            engine.configure_dsp(bands=[1] * 10, preamp=-4, balance=.2)
            self.assertEqual(set(engine.filters), {"equalizer-10bands", "volume", "audiopanorama"})
            engine.load(self.file)
            self.until(engine, lambda events: ("ended", None) in events)

    def test_spectrum_uses_decoded_audio(self):
        engine, _ = self.make_engine()
        if not engine.supports("spectrum"):
            self.skipTest("GStreamer spectrum plug-in is unavailable")
        engine.configure_dsp(spectrum=True)
        self.assertTrue(engine.load(self.file))
        events = self.until(engine, lambda events: ("ended", None) in events)
        magnitudes = [message for event, message in events if event == "spectrum"]
        self.assertTrue(magnitudes)
        self.assertTrue(all(len(bands) == 32 for bands in magnitudes))
        self.assertTrue(any(max(bands) > -80 for bands in magnitudes))

    def test_index_incremental_missing_file_and_recovery(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "music"
            root.mkdir()
            file = root / self.file.name
            shutil.copy(self.file, file)
            db = Catalog(Path(temp) / "data")

            def run():
                return scan(db, [str(root)], playback, lambda *_: None, lambda: False)

            self.assertEqual(run()[:3], (1, 0, 0))
            track = db.tracks()[0]
            self.assertEqual((track.title, track.artist, track.codec, track.rate, track.depth),
                             ("Reference", "Sonora Test", "FLAC", 96000, 16))
            self.assertEqual(run()[:3], (0, 1, 0))
            file.rename(root / "held")
            run()
            self.assertTrue(db.track(track.id).missing)
            (root / "held").rename(file)
            run()
            self.assertFalse(db.track(track.id).missing)
