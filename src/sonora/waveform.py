"""Decode a bounded peak envelope independently of the playback pipeline."""
from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
from time import monotonic

from PySide6.QtCore import QObject, QThread, Signal

from .playback import GLib, Gst

PEAKS = 320


def select_audio_stream(_source, collection, stream):
    for index in range(collection.get_size()):
        candidate = collection.get_stream(index)
        if candidate.get_stream_type() & Gst.StreamType.AUDIO:
            return int(candidate.get_stream_id() == stream.get_stream_id())
    return 0


def decode_peaks(path, duration, canceled, start=0, end=0):
    if canceled() or duration <= 0 or not Gst.ElementFactory.find("level"):
        return ()
    deadline = monotonic() + 20
    for direct in (True, False):
        peaks = analyze_envelope(path, duration, canceled, start, end, deadline, direct)
        if peaks or canceled() or monotonic() >= deadline:
            return peaks
    return ()


def analyze_envelope(path, duration, canceled, start, end, deadline, direct):
    count = min(PEAKS, max(1, duration // 8))
    total = duration * Gst.MSECOND
    interval = max(Gst.MSECOND, total // count)
    source = Gst.ElementFactory.make("uridecodebin3" if direct else "playbin3")
    if source is None:
        return ()
    sink = Gst.parse_bin_from_description("audioconvert ! level name=peaks ! fakesink sync=false", True)
    meter = sink.get_by_name("peaks")
    meter.set_property("interval", interval)
    source.set_property("uri", Path(path).absolute().as_uri())
    if direct:
        sink_pad = sink.get_static_pad("sink")

        def link_audio(_source, pad):
            if pad.get_name().startswith("audio_") and not sink_pad.is_linked():
                pad.link(sink_pad)

        source.connect("select-stream", select_audio_stream)
        source.connect("pad-added", link_audio)
        decoder = Gst.Pipeline.new()
        decoder.add(source)
        decoder.add(sink)
    else:
        # Some demuxers expose their raw audio only after playbin negotiates a sink.
        source.set_property("flags", 2)
        source.set_property("audio-sink", sink)
        decoder = source
    peaks = [0.0] * count
    messages = Gst.MessageType.ELEMENT | Gst.MessageType.ERROR | Gst.MessageType.EOS
    bus = decoder.get_bus()
    last_message = monotonic()
    saw_samples = False
    try:
        if decoder.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            return ()
        while not canceled():
            message = bus.timed_pop_filtered(60 * Gst.MSECOND, messages)
            now = monotonic()
            if now >= deadline or now - last_message > 4:
                return ()
            if message is None:
                continue
            if message.type == Gst.MessageType.EOS:
                break
            if message.type == Gst.MessageType.ERROR:
                return ()
            if message.src != meter:
                continue
            last_message = now
            data = message.get_structure()
            if data is None or data.get_name() != "level":
                continue
            valid, timestamp = data.get_uint64("stream-time")
            if not valid or timestamp == Gst.CLOCK_TIME_NONE:
                continue
            timestamp -= start
            if timestamp < 0:
                continue
            if timestamp >= total:
                if end:
                    break
                continue
            saw_samples = True
            peak = max(data.get_value("peak"), default=-60)
            bucket = min(count - 1, (timestamp + interval // 2) // interval)
            if peak > -60:
                peaks[bucket] = max(peaks[bucket], 10 ** (min(peak, 0) / 35))
    finally:
        decoder.set_state(Gst.State.NULL)
    if saw_samples and not canceled():
        ceiling = max(peaks) or 1
        return tuple(peak / ceiling for peak in peaks)
    return ()


class PeakJob(QThread):
    def __init__(self, key, parent):
        super().__init__(parent)
        self.key = key
        self.peaks = None

    def run(self):
        path, duration, _, _, start, end = self.key
        try:
            peaks = decode_peaks(path, duration, self.isInterruptionRequested, start, end)
        except (ValueError, TypeError, OSError, GLib.Error):
            peaks = ()
        if not self.isInterruptionRequested():
            self.peaks = peaks


class WaveformLoader(QObject):
    """Load the current track with one low-priority worker and an in-memory LRU."""
    updated = Signal(object)

    def __init__(self, parent):
        super().__init__(parent)
        self.track = None
        self.key = None
        self.job = None
        self.peaks = ()
        self.cache = OrderedDict()

    def select(self, track):
        if track is self.track:
            return
        self.track = track
        key = None
        if track and track.duration > 0:
            try:
                info = Path(track.path).stat()
                key = (track.path, track.duration, info.st_mtime_ns, info.st_size, track.segment_start, track.segment_end)
            except OSError:
                pass
        if key == self.key:
            return
        self.key = key
        self.peaks = self.cache.get(key, ())
        self.updated.emit(self.peaks)
        if self.job:
            self.job.requestInterruption()
        self._load()

    def _load(self):
        if self.key in self.cache:
            self.cache.move_to_end(self.key)
        elif self.key is not None and self.job is None:
            self.job = PeakJob(self.key, self)
            self.job.finished.connect(self._finished)
            self.job.start(QThread.Priority.LowPriority)

    def _finished(self):
        job, self.job = self.job, None
        if job.peaks is not None:
            self.cache[job.key] = job.peaks
            if len(self.cache) > 32:
                self.cache.popitem(last=False)
            if job.key == self.key:
                self.peaks = job.peaks
                self.updated.emit(self.peaks)
        job.deleteLater()
        self._load()

    def stop(self):
        self.select(None)
        return self.job if self.job and self.job.isRunning() else None
