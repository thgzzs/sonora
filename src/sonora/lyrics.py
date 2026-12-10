"""Read local lyrics and synchronized ID3/LRC metadata."""
from __future__ import annotations

import re
from pathlib import Path

import mutagen

STAMP = r"(\d{1,6}):([0-5]\d)(?:[.:](\d{1,3}))?"
PREFIX = re.compile(r"^\s*((?:\[" + STAMP + r"\])+)")
TIMESTAMP = re.compile(r"\[" + STAMP + r"\]")
ENHANCED = re.compile(r"<" + STAMP + r">")
METADATA = re.compile(r"^\s*\[[a-z]+:.*\]\s*$", re.IGNORECASE)
OFFSET = re.compile(r"(?im)^\s*\[offset:\s*([+-]?\d{1,8})\s*\]\s*$")


def parse_lyrics(text):
    offset = OFFSET.search(text)
    shift = int(offset[1]) if offset else 0
    timed, plain = [], []
    for line in text.splitlines():
        match = PREFIX.match(line)
        if match:
            caption = ENHANCED.sub("", line[match.end():]).strip()
            if caption:
                for minutes, seconds, fraction in TIMESTAMP.findall(match[1]):
                    stamp = (int(minutes) * 60 + int(seconds)) * 1000
                    timed.append((max(0, stamp + int((fraction + "000")[:3]) + shift), caption))
        elif line.strip() and not METADATA.match(line):
            plain.append((None, line.strip()))
    return sorted(timed, key=lambda row: row[0]) or plain


def load_lyrics(track):
    lines = source_lyrics(Path(track.path))
    if not (track.segment_start or track.segment_end):
        return lines
    start = track.segment_start // 1_000_000
    return [(stamp - start, text) for stamp, text in lines
            if stamp is not None and start <= stamp < start + track.duration]


def read_lyrics_file(path):
    with Path(path).open("rb") as source:
        data = source.read(1_000_001)
    if len(data) > 1_000_000:
        raise ValueError("Choose a lyrics file under 1 MB.")
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        words = data.decode(encoding)
    except UnicodeError:
        raise ValueError("Choose a UTF-8 or UTF-16 lyrics file.") from None
    if "\x00" in words or not parse_lyrics(words):
        raise ValueError("The file does not contain readable lyrics.")
    return words


def source_lyrics(path):
    for extension in (".lrc", ".txt"):
        try:
            with path.with_suffix(extension).open("rb") as source:
                data = source.read(1_000_001)
            if len(data) <= 1_000_000:
                encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
                lines = parse_lyrics(data.decode(encoding, errors="replace"))
                if lines:
                    return lines
        except OSError:
            continue
    try:
        file = mutagen.File(path)
        tags = file.tags if file else None
        if tags and hasattr(tags, "getall"):
            for frame in tags.getall("SYLT"):
                if frame.format == 2:
                    return sorted((max(0, int(position)), words.strip())
                                  for words, position in frame.text if words.strip())
            frames = tags.getall("USLT")
            if frames:
                return parse_lyrics(frames[0].text)
        elif tags:
            value = tags.get("lyrics") or tags.get("©lyr") or tags.get("unsyncedlyrics")
            if value:
                return parse_lyrics(str(value[0]))
    except (OSError, mutagen.MutagenError, ValueError):
        pass
    return []
