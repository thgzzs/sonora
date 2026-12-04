"""Parse bounded local CUE sheets with frame-accurate track boundaries."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class CueTrack:
    number: int
    source: Path
    start: int
    title: str
    artist: str


@dataclass(frozen=True, slots=True)
class CueSheet:
    title: str
    artist: str
    tracks: tuple[CueTrack, ...]


def read_cue(path):
    path = Path(path).resolve()
    with path.open("rb") as source:
        data = source.read(524_289)
    if len(data) > 524_288:
        raise ValueError("CUE sheet exceeds 512 KiB.")
    try:
        text = data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")

    album = artist = ""
    tracks = []
    source = None
    current = None
    numbers = set()
    latest = {}

    def finish():
        if current is not None:
            number, source, start, title, performer = current
            if start is None:
                raise ValueError(f"Track {number:02d} has no INDEX 01.")
            if start <= latest.get(source, -1):
                raise ValueError("Track indexes must increase within each source file.")
            latest[source] = start
            tracks.append(CueTrack(number, source, start, title, performer))

    for raw in text.splitlines():
        parts = raw.strip().split(None, 1)
        if len(parts) < 2:
            continue
        command, value = parts[0].upper(), parts[1].strip()
        if command == "FILE":
            finish()
            current = None
            name = re.fullmatch(r'(?:"([^"]+)"|(.+?))\s+\S+', value)
            if name is None:
                raise ValueError("Invalid FILE directive.")
            filename = name[1] or name[2]
            if re.match(r"^(?:[a-zA-Z]:|[/\\])", filename):
                raise ValueError("CUE source paths must be relative to the sheet.")
            source = (path.parent / filename.replace("\\", "/")).resolve()
            if not source.is_relative_to(path.parent):
                raise ValueError("CUE source paths must stay within the sheet’s folder.")
        elif command == "TRACK":
            finish()
            current = None
            match = re.fullmatch(r"(\d{1,3})\s+(\S+)", value)
            if match is None:
                raise ValueError("Invalid TRACK directive.")
            number = int(match[1])
            if number in numbers or not 1 <= number <= 99 or source is None:
                raise ValueError("CUE track numbers must be unique and associated with a source file.")
            numbers.add(number)
            if match[2].upper() == "AUDIO":
                current = [number, source, None, "", ""]
        elif command == "INDEX" and current is not None:
            match = re.fullmatch(r"(\d\d)\s+(\d{1,4}):(\d\d):(\d\d)", value)
            if match is None or int(match[3]) > 59 or int(match[4]) > 74:
                raise ValueError("Invalid CUE index timestamp.")
            if match[1] == "01":
                if current[2] is not None:
                    raise ValueError("A CUE track has more than one INDEX 01.")
                current[2] = ((int(match[2]) * 60 + int(match[3])) * 75 + int(match[4])) * 1_000_000_000 // 75
        elif command in ("TITLE", "PERFORMER"):
            value = value.removeprefix('"').removesuffix('"')
            if current is not None:
                current[3 if command == "TITLE" else 4] = value
            elif not tracks and source is None:
                if command == "TITLE":
                    album = value
                else:
                    artist = value
    finish()
    if not tracks:
        raise ValueError("No audio tracks were found in the CUE sheet.")
    return CueSheet(album, artist, tuple(tracks))
