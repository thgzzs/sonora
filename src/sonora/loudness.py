"""Local ReplayGain analysis using the GStreamer replaygain plug-in."""
from __future__ import annotations

from contextlib import closing
from hashlib import sha256
from math import isfinite, log10
from pathlib import Path
from time import monotonic

from .playback import Gst

TAG_NAMES = (Gst.TAG_TRACK_GAIN, Gst.TAG_TRACK_PEAK, Gst.TAG_ALBUM_GAIN, Gst.TAG_ALBUM_PEAK)


def decode_gain(pipeline, file, stopped):
    source = pipeline.get_by_name("source")
    source.set_property("uri", Path(file).absolute().as_uri())
    bus = pipeline.get_bus()
    watch = Gst.MessageType.TAG | Gst.MessageType.EOS | Gst.MessageType.ERROR
    started = monotonic()
    result = None
    pipeline.set_state(Gst.State.PLAYING)
    while not stopped():
        event = bus.timed_pop_filtered(70 * Gst.MSECOND, watch)
        if monotonic() - started > 180:
            raise ValueError("Could not finish analyzing this recording.")
        if event is None:
            continue
        if event.type == Gst.MessageType.ERROR:
            raise ValueError(event.parse_error()[0].message)
        if event.type == Gst.MessageType.EOS:
            if result is None:
                raise ValueError("Audio was too short or could not be analyzed.")
            return result
        tags = event.parse_tag()
        gain = tuple(value if found and isfinite(value) else None for found, value in
                     (tags.get_double(key) for key in TAG_NAMES))
        if gain[0] is not None and gain[1] is not None:
            result = gain
    return None


def new_pipeline():
    pipeline = Gst.parse_launch(
        "audioconvert name=input ! audioresample ! audio/x-raw,format=F32LE,channels=2 "
        "! rganalysis name=analysis forced=true ! fakesink name=result sync=false"
    )
    source = Gst.ElementFactory.make("uridecodebin", "source")
    source.set_property("caps", Gst.Caps.from_string("audio/x-raw"))
    pipeline.add(source)
    target = pipeline.get_by_name("input").get_static_pad("sink")

    def connect_audio(_, pad):
        caps = pad.get_current_caps()
        if caps and caps.get_structure(0).get_name() == "audio/x-raw" and not target.is_linked():
            pad.link(target)

    source.connect("pad-added", connect_audio)
    return pipeline


def save_gain(catalog, rows):
    with closing(catalog.connect()) as db, db:
        db.executemany("""INSERT INTO replaygain
            SELECT id, mtime, size, ?, ?, ?, ?, ? FROM tracks WHERE id=? AND mtime=? AND size=? AND missing=0
            ON CONFLICT(track) DO UPDATE SET mtime=excluded.mtime,size=excluded.size,
            track_gain=excluded.track_gain,track_peak=excluded.track_peak,
            album_gain=excluded.album_gain,album_peak=excluded.album_peak,album_key=excluded.album_key""", rows)


def analyze(catalog, tracks, album, stopped, progress):
    if not Gst.ElementFactory.find("rganalysis"):
        raise ValueError("The GStreamer ReplayGain analyzer is unavailable.")
    if not tracks:
        return 0, 0, [], False
    errors = []
    rows = []
    for track in tracks:
        if stopped():
            return 0, 0, errors, True
        try:
            if track.cue_path:
                raise ValueError("Analyze the source file for a CUE track.")
            info = Path(track.path).stat()
            expected = (info.st_mtime_ns, info.st_size)
            saved = catalog.query("SELECT mtime,size FROM tracks WHERE id=? AND missing=0", (track.id,))
            if track.channels > 2:
                raise ValueError("ReplayGain analysis currently supports mono and stereo.")
            if saved != [expected]:
                raise ValueError("Rescan this file before analyzing it.")
            rows.append((track, *expected))
        except (OSError, ValueError) as exc:
            errors.append(f"{Path(track.path).name}: {exc}")
    if album and errors:
        return 0, 0, errors, False
    album_key = sha256(repr(sorted((track.id, mtime, size) for track, mtime, size in rows)).encode()).hexdigest() if album else ""
    cached = 0
    pending = []
    for track, mtime, size in rows:
        previous = catalog.replaygain(track.id)
        if previous and (not album or previous[-1] == album_key and previous[2] is not None):
            cached += 1
        else:
            pending.append((track, mtime, size))
    if not pending:
        return 0, cached, errors, stopped()

    pipeline = new_pipeline()
    meter = pipeline.get_by_name("analysis")
    work = rows if album else pending
    if album:
        meter.set_property("num-tracks", len(work))
        cached = 0
    done = []
    album_gain = album_peak = None
    try:
        for index, (track, mtime, size) in enumerate(work, 1):
            if stopped():
                break
            try:
                result = decode_gain(pipeline, track.path, stopped)
                if result is None:
                    break
                track_gain, track_peak, album_gain, album_peak = result
                info = Path(track.path).stat()
                if (info.st_mtime_ns, info.st_size) != (mtime, size):
                    raise ValueError("File changed during analysis.")
                done.append((track_gain, track_peak, track.id, mtime, size))
                if not album:
                    save_gain(catalog, [(track_gain, track_peak, None, None, "", track.id, mtime, size)])
            except (OSError, ValueError) as exc:
                errors.append(f"{Path(track.path).name}: {exc}")
                if album:
                    break
            finally:
                meter.set_locked_state(album)
                pipeline.set_state(Gst.State.NULL)
            progress(index, len(work))
        if album:
            if len(done) == len(work) and album_gain is not None and album_peak is not None and not stopped():
                save_gain(catalog, [(gain, peak, album_gain, album_peak, album_key, key, mtime, size)
                                    for gain, peak, key, mtime, size in done])
            else:
                if not errors and not stopped():
                    errors.append("The analyzer did not return a complete album measurement.")
                done.clear()
    finally:
        meter.set_locked_state(False)
        meter.set_state(Gst.State.NULL)
        pipeline.set_state(Gst.State.NULL)
    return len(done), cached, errors, stopped()


def fallback_gain(gains, album_mode=False, preamp=0):
    if not gains:
        return 0.0
    track_gain, track_peak, album_gain, album_peak, _ = gains
    gain, peak = (album_gain, album_peak) if album_mode and album_gain is not None else (track_gain, track_peak)
    if peak and peak > 0:
        gain = min(gain, -20 * log10(peak) - max(0, preamp))
    return max(-60, min(60, gain))
