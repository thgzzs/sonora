"""Linux desktop media controls on the existing GIO session bus."""
from __future__ import annotations

import math
import os
from threading import Event, Thread

from PySide6.QtCore import QObject, QUrl, Qt, Signal
from gi.repository import Gio, GLib

from .identity import APP_NAME
from .playback import Gst


ROOT = "org.mpris.MediaPlayer2"
PLAYER = ROOT + ".Player"
OBJECT = "/org/mpris/MediaPlayer2"
PROPERTIES = "org.freedesktop.DBus.Properties"
REPEATS = ("None", "Playlist", "Track")

ROOT_PROPERTIES = {"CanQuit": ("b", True), "CanRaise": ("b", True), "HasTrackList": ("b", False),
                   "Identity": ("s", APP_NAME), "DesktopEntry": ("s", "stoctave"),
                   "SupportedUriSchemes": ("as", ["file"]), "SupportedMimeTypes": ("as", [])}
PLAYER_PROPERTIES = {
    "PlaybackStatus": "s", "LoopStatus": "s", "Rate": "d", "Shuffle": "b", "Metadata": "a{sv}",
    "Volume": "d", "Position": "x", "MinimumRate": "d", "MaximumRate": "d",
    "CanGoNext": "b", "CanGoPrevious": "b", "CanPlay": "b", "CanPause": "b", "CanSeek": "b", "CanControl": "b",
}
WRITABLE = {"LoopStatus", "Rate", "Shuffle", "Volume"}
METHODS = {
    "Play": "", "Pause": "", "PlayPause": "", "Stop": "", "Next": "", "Previous": "",
    "Seek": "x", "SetPosition": "ox", "OpenUri": "s",
}


def interface_xml():
    root = "".join(f'<property name="{key}" type="{sig}" access="read"/>' for key, (sig, _) in ROOT_PROPERTIES.items())
    player = ""
    for key, sig in PLAYER_PROPERTIES.items():
        mode = "readwrite" if key in WRITABLE else "read"
        player += f'<property name="{key}" type="{sig}" access="{mode}">'
        if key == "Position":
            player += f'<annotation name="{PROPERTIES}.EmitsChangedSignal" value="false"/>'
        player += "</property>"
    for name, signature in METHODS.items():
        args = "".join(f'<arg type="{kind}" direction="in"/>' for kind in signature)
        player += f'<method name="{name}">{args}</method>'
    return (f'<node><interface name="{ROOT}"><method name="Raise"/><method name="Quit"/>{root}</interface>'
            f'<interface name="{PLAYER}">{player}<signal name="Seeked"><arg type="x"/></signal></interface></node>')


def track_path(track):
    if track and track.live:
        return f"{OBJECT}/track/r{-track.id}"
    return f"{OBJECT}/track/t{track.id}" if track else f"{OBJECT}/TrackList/NoTrack"


class Mpris(QObject):
    requested = Signal(str, object)

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.name = f"{ROOT}.stoctave.instance{os.getpid()}"
        self.context = GLib.MainContext.new()
        self.loop = GLib.MainLoop.new(self.context, False)
        self.connection = None
        self.ready = Event()
        self.closing = Event()
        self.properties = {}
        self.key = None
        self.position = 0
        self.sync()
        self.requested.connect(self.dispatch, Qt.ConnectionType.QueuedConnection)
        Thread(target=self.serve, name="Stoctave MPRIS", daemon=True).start()

    def serve(self):
        self.context.push_thread_default()
        connection = None
        registration = []
        owner = 0
        try:
            connection = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            node = Gio.DBusNodeInfo.new_for_xml(interface_xml())
            for interface in node.interfaces:
                registration.append(connection.register_object(
                    OBJECT, interface, self.handle_method, self.get_property,
                    self.set_property if interface.name == PLAYER else None))
            self.connection = connection
            owner = Gio.bus_own_name_on_connection(
                connection, self.name, Gio.BusNameOwnerFlags.NONE, self.name_acquired, self.name_lost)
            if not self.closing.is_set():
                self.loop.run()
        except GLib.Error:
            pass
        finally:
            self.connection = None
            self.ready.clear()
            if owner:
                Gio.bus_unown_name(owner)
            for entry in registration:
                connection.unregister_object(entry)
            self.context.pop_thread_default()

    def name_acquired(self, _connection, _name):
        self.ready.set()

    def name_lost(self, _connection, _name):
        self.ready.clear()

    def handle_method(self, connection, sender, path, interface, method, arguments, invocation):
        del connection, sender, path, interface
        if self.closing.is_set():
            invocation.return_dbus_error(f"{ROOT}.Unavailable", "Stoctave is closing")
            return
        args = arguments.unpack()
        if method == "OpenUri":
            url = QUrl(args[0])
            if not url.isLocalFile() or url.host() not in ("", "localhost"):
                invocation.return_dbus_error("org.freedesktop.DBus.Error.InvalidArgs", "Choose a local file")
                return
            args = (url.toLocalFile(),)
        self.requested.emit(method, args)
        invocation.return_value(None)

    def get_property(self, _connection, _sender, _path, interface, name):
        if interface == ROOT:
            return GLib.Variant(*ROOT_PROPERTIES[name])
        if name == "Position":
            return GLib.Variant("x", self.position)
        return self.properties.get(name)

    def set_property(self, _connection, _sender, _path, _interface, name, value):
        data = value.unpack()
        if self.closing.is_set() or name not in WRITABLE:
            return False
        if name == "Rate":
            return data == 1.0
        if name == "LoopStatus" and data not in REPEATS:
            return False
        if name == "Volume" and (not math.isfinite(data) or data < 0):
            return False
        self.requested.emit(name, (data,))
        return True

    def dispatch(self, method, args):
        host = self.window
        if self.closing.is_set() or host.closing:
            return
        media = {"Play": 1, "Pause": 2, "Next": 3, "Previous": 4, "Stop": 5}
        if method in media:
            host.media_command(media[method], 0)
        elif method == "PlayPause":
            host.toggle_play()
        elif method == "Raise":
            host.restore_from_tray()
        elif method == "Quit":
            host.quit_player()
        elif method == "OpenUri":
            host.play_file(args[0])
        elif method == "Seek":
            target = host.position + int(args[0] / 1000)
            if host.current and target >= host.current.duration and host.next_button.isEnabled():
                host.next()
            else:
                host.seek(target)
        elif method == "SetPosition" and args[0] == track_path(host.current):
            if host.current and 0 <= args[1] <= host.current.duration * 1000:
                host.seek(args[1] // 1000)
        elif method == "Volume":
            level = round(100 * min(1.0, args[0]))
            if host.volume_bar.value() == level:
                host.change_volume(level)
            else:
                host.volume_bar.setValue(level)
        elif method == "Shuffle":
            host.queue.shuffle(args[0])
            host.queue_edited()
        elif method == "LoopStatus":
            host.queue.repeat = REPEATS.index(args[0])
            host.queue_edited()
        self.sync()

    def sync(self):
        host = self.window
        track = host.current
        self.position = max(0, host.position) * 1000
        status = "Playing" if host.is_playing else "Stopped" if host.engine.wanted == Gst.State.NULL else "Paused"
        key = (track, status, host.queue.repeat, host.queue.shuffled, host.volume, host.muted,
               host.next_button.isEnabled(), host.play_button.isEnabled(), host.can_seek())
        if key == self.key:
            return
        self.key = key
        metadata = {"mpris:trackid": GLib.Variant("o", track_path(track))}
        if track:
            metadata.update({"xesam:title": GLib.Variant("s", track.title),
                             "xesam:album": GLib.Variant("s", track.album),
                             "xesam:artist": GLib.Variant("as", [track.artist] if track.artist else [])})
            if not track.live:
                metadata["mpris:length"] = GLib.Variant("x", track.duration * 1000)
            if not track.streamed:
                metadata["xesam:url"] = GLib.Variant("s", QUrl.fromLocalFile(track.path).toString())
            if track.artwork:
                metadata["mpris:artUrl"] = GLib.Variant("s", (host.db.artwork / track.artwork).absolute().as_uri())
        values = {
            "PlaybackStatus": status, "LoopStatus": REPEATS[host.queue.repeat], "Rate": 1.0,
            "Shuffle": host.queue.shuffled, "Metadata": metadata,
            "Volume": 0.0 if host.muted else host.volume / 100, "MinimumRate": 1.0, "MaximumRate": 1.0,
            "CanGoNext": host.next_button.isEnabled(), "CanGoPrevious": bool(track),
            "CanPlay": host.play_button.isEnabled(), "CanPause": bool(track), "CanSeek": host.can_seek(),
            "CanControl": True,
        }
        latest = {name: GLib.Variant(PLAYER_PROPERTIES[name], value) for name, value in values.items()}
        changed = {name: value for name, value in latest.items() if self.properties.get(name) != value}
        self.properties = latest
        if changed:
            self.emit(PROPERTIES, "PropertiesChanged", GLib.Variant("(sa{sv}as)", (PLAYER, changed, [])))

    def seeked(self, position):
        self.position = position * 1000
        self.emit(PLAYER, "Seeked", GLib.Variant("(x)", (self.position,)))

    def emit(self, interface, signal, arguments):
        if (connection := self.connection) is not None and not self.closing.is_set():
            try:
                connection.emit_signal(None, OBJECT, interface, signal, arguments)
            except GLib.Error:
                pass

    def close(self):
        self.closing.set()
        if self.connection is None:
            return
        source = GLib.idle_source_new()

        def quit_loop(*_):
            self.loop.quit()
            return GLib.SOURCE_REMOVE

        source.set_callback(quit_loop)
        source.attach(self.context)
