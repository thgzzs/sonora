"""GStreamer playback adapter and the application's ordered play queue."""
from __future__ import annotations

import random
import threading
from pathlib import Path

import gi

gi.require_version("Gst", "1.0")
gi.require_version("GstPbutils", "1.0")
from gi.repository import GLib, Gst, GstPbutils


class AudioEngine:
    """GStreamer owns decoding, clocking, DSP and the audio sink."""

    def __init__(self, sink=None):
        Gst.init(None)
        self.pipeline = Gst.ElementFactory.make("playbin3")
        if self.pipeline is None:
            raise RuntimeError("GStreamer playbin3 is unavailable. Install gst-plugins-base.")
        self.bus = self.pipeline.get_bus()
        self.lock = threading.RLock()
        self.following = None
        self.handoff = None
        self.started = False
        self.wanted = Gst.State.NULL
        self.pending_seek = None
        self.sink = sink
        self.device = ""
        self.monitor = None
        self.pipeline.set_property("flags", 2 | 16 | 2048)
        if sink:
            self.pipeline.set_property("audio-sink", sink)
        self.filters = {}
        self.pipeline.connect("about-to-finish", self._about_to_finish)

    def configure_buffer(self, milliseconds):
        duration = int(milliseconds) * Gst.MSECOND if milliseconds else -1
        self.pipeline.set_property("buffer-duration", duration)
        flags = int(self.pipeline.get_property("flags"))
        self.pipeline.set_property("flags", flags | 256 if milliseconds else flags & ~256)

    def close(self):
        self.stop()
        if self.monitor:
            self.monitor.stop()

    def stop(self):
        with self.lock:
            self.started = False
            self.following = None
            self.handoff = None
        self.pending_seek = None
        self.wanted = Gst.State.NULL
        self.pipeline.set_state(Gst.State.NULL)
        while self.bus.pop():
            pass

    def load(self, path, *, playing=True, offset=0, following=None):
        self.stop()
        self.pipeline.set_property("uri", Path(path).absolute().as_uri())
        self.set_following(following)
        self.pending_seek = offset if offset else None
        self.wanted = Gst.State.PLAYING if playing else Gst.State.PAUSED
        # Seek after preroll, before releasing the pipeline to start playback.
        requested = Gst.State.PAUSED if self.pending_seek is not None else self.wanted
        return self.pipeline.set_state(requested) != Gst.StateChangeReturn.FAILURE

    def set_playing(self, playing):
        self.wanted = Gst.State.PLAYING if playing else Gst.State.PAUSED
        if self.pending_seek is None:
            self.pipeline.set_state(self.wanted)

    def seek(self, milliseconds):
        if self.pending_seek is not None:
            self.pending_seek = max(0, int(milliseconds))
            return True
        return self.pipeline.seek_simple(
            Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE,
            max(0, int(milliseconds)) * Gst.MSECOND,
        )

    def position(self):
        if self.pending_seek is not None:
            return self.pending_seek
        ok, value = self.pipeline.query_position(Gst.Format.TIME)
        return value // Gst.MSECOND if ok and value >= 0 else 0

    def volume(self, volume, muted=False):
        self.pipeline.set_property("volume", min(1.0, max(0.0, volume)))
        self.pipeline.set_property("mute", muted)

    def set_following(self, path=None):
        with self.lock:
            if self.handoff is None:
                self.following = Path(path).absolute().as_uri() if path else None
                return True
        return False

    def _about_to_finish(self, playbin):
        with self.lock:
            if self.following is not None and self.handoff is None:
                self.handoff = self.following
                self.following = None
                playbin.set_property("uri", self.handoff)

    def poll(self):
        events = []
        while (message := self.bus.pop()) is not None:
            kind = message.type
            if kind == Gst.MessageType.ERROR:
                error, _debug = message.parse_error()
                events.append(("error", error.message))
            elif kind == Gst.MessageType.STREAM_START:
                with self.lock:
                    if self.started and self.handoff:
                        events.append(("advance", self.handoff))
                        self.handoff = None
                    self.started = True
            elif kind == Gst.MessageType.ASYNC_DONE and self.pending_seek is not None:
                offset = self.pending_seek
                self.pending_seek = None
                self.seek(offset)
                self.pipeline.set_state(self.wanted)
            elif kind == Gst.MessageType.ELEMENT:
                structure = message.get_structure()
                if structure and structure.get_name() == "spectrum":
                    # get_value cannot marshal GstValueList without the optional gst-python overrides.
                    ok, values = structure.get_list("magnitude")
                    if ok:
                        events.append(("spectrum", tuple(values.get_nth(i) for i in range(values.n_values))))
            elif kind == Gst.MessageType.EOS:
                events.append(("ended", None))
        return events

    def devices(self):
        if self.monitor is None:
            self.monitor = Gst.DeviceMonitor.new()
            self.monitor.add_filter("Audio/Sink", Gst.Caps.from_string("audio/x-raw"))
            self.monitor.start()
        devices = {}
        for device in self.monitor.get_devices():
            name = device.get_display_name()
            props = device.get_properties()
            key = next((str(props.get_value(field)) for field in ("device.id", "device.path", "node.name", "device.name")
                        if props and props.has_field(field)), name)
            devices[key] = (name, device)
        return devices

    def choose_device(self, key):
        if key == "":
            self.stop()
            self.sink = None
        else:
            entry = self.devices().get(key)
            sink = entry[1].create_element(None) if entry else None
            if sink is None:
                return False
            self.stop()
            self.sink = sink
        self.pipeline.set_property("audio-sink", self.sink)
        self.device = key
        return True

    @staticmethod
    def supports(name):
        return bool(Gst.ElementFactory.find(name))

    def configure_dsp(self, *, replaygain=False, bands=(), preamp=0, balance=0, spectrum=False, spectrum_bands=32):
        self.stop()
        filters = []
        self.filters = {}
        for kind, enabled in [
            ("rgvolume", replaygain), ("equalizer-10bands", any(bands)),
            ("volume", preamp != 0), ("audiopanorama", balance != 0), ("spectrum", spectrum),
        ]:
            if enabled:
                element = Gst.ElementFactory.make(kind)
                if element is None:
                    raise RuntimeError(f"GStreamer plug-in {kind} is unavailable.")
                filters.append(element)
                self.filters[kind] = element
        if "equalizer-10bands" in self.filters:
            for i, gain in enumerate(bands):
                self.filters["equalizer-10bands"].set_property(f"band{i}", gain)
        if "volume" in self.filters:
            self.filters["volume"].set_property("volume", 10 ** (preamp / 20))
        if "audiopanorama" in self.filters:
            self.filters["audiopanorama"].set_property("panorama", balance)
        if "rgvolume" in self.filters:
            self.filters["rgvolume"].set_property("album-mode", False)
        if "spectrum" in self.filters:
            self.filters["spectrum"].set_property("bands", spectrum_bands if spectrum_bands in (16, 32, 64) else 32)
            self.filters["spectrum"].set_property("interval", 100_000_000)
        if not filters:
            self.pipeline.set_property("audio-filter", None)
            return
        chain = Gst.Bin.new("sonora-dsp")
        items = [Gst.ElementFactory.make("audioconvert"), *filters, Gst.ElementFactory.make("audioconvert")]
        for current in items:
            chain.add(current)
        for source, target in zip(items, items[1:]):
            if not source.link(target):
                raise RuntimeError("Unable to link the audio filter chain.")
        chain.add_pad(Gst.GhostPad.new("sink", items[0].get_static_pad("sink")))
        chain.add_pad(Gst.GhostPad.new("src", items[-1].get_static_pad("src")))
        self.pipeline.set_property("audio-filter", chain)

    def signal_format(self):
        sink = self.pipeline.get_property("audio-sink")
        if sink:
            pad = sink.get_static_pad("sink")
            caps = pad.get_current_caps() if pad else None
            if caps and caps.get_size():
                fields = caps.get_structure(0)
                return " · ".join(str(fields.get_value(key)) + suffix for key, suffix in (
                    ("format", ""), ("rate", " Hz"), ("channels", " ch"),
                ) if fields.has_field(key))
        return ""


class PlayQueue:
    def __init__(self, state=None):
        state = state or {}
        self.current = state.get("current")
        self.upcoming = list(state.get("upcoming", []))
        self.previous = list(state.get("previous", []))
        self.cycle = list(state.get("cycle", []))
        self.shuffled = bool(state.get("shuffle"))
        self.repeat = state.get("repeat", 0)

    def dump(self):
        return dict(current=self.current, upcoming=self.upcoming, previous=self.previous,
                    cycle=self.cycle, shuffle=self.shuffled, repeat=self.repeat)

    def start(self, collection, index=0):
        self.cycle = list(collection)
        self.current = self.cycle[index]
        self.previous = self.cycle[:index]
        self.upcoming = self.cycle[index + 1:]
        if self.shuffled:
            self.upcoming = self.cycle[:index] + self.upcoming
            random.shuffle(self.upcoming)
            self.previous = []

    def peek(self, *, automatic=True):
        if self.repeat == 2 and automatic:
            return self.current
        if self.upcoming:
            return self.upcoming[0]
        if self.repeat == 1 and self.cycle:
            return self.cycle[0]
        return None

    def advance(self, *, automatic=True):
        target = self.peek(automatic=automatic)
        if target is None:
            return None
        if self.repeat == 2 and automatic:
            return self.current
        if not self.upcoming:
            self.upcoming = self.cycle.copy()
        if self.current is not None:
            self.previous.append(self.current)
        self.current = self.upcoming.pop(0)
        return self.current

    def back(self):
        if self.previous:
            if self.current is not None:
                self.upcoming.insert(0, self.current)
            self.current = self.previous.pop()
        return self.current

    def shuffle(self, enabled):
        self.shuffled = enabled
        if enabled:
            random.shuffle(self.upcoming)
        else:
            order = {key: index for index, key in enumerate(self.cycle)}
            self.upcoming.sort(key=lambda key: order.get(key, len(order)))
