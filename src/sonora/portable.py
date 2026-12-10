"""Portable, credential-free references for manual playlists and playlist snapshots."""
from __future__ import annotations

import hashlib
import json
import time
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from tempfile import NamedTemporaryFile
from urllib.parse import quote, urlsplit
from uuid import UUID

from .library import AUDIO, AVAILABLE, OFFLINE, PAGE, PLAYLIST_INSERT, path_status

FORMAT = "stoctave-playlist"
MAX_BYTES = 4 * 1024 * 1024
MAX_ENTRIES = 10_000
UNLINKED = "portable:"
NO_RADIO_ADDRESS = "stoctave-radio:"


@dataclass(frozen=True, slots=True)
class PortablePlaylist:
    name: str
    entries: tuple[dict, ...]


def text(value, limit=250):
    return " ".join(value.split())[:limit] if isinstance(value, str) else ""


def identifier(value):
    if (isinstance(value, str) and 0 < len(value) <= 500 and "://" not in value
            and not any(ord(char) < 32 or ord(char) == 127 for char in value)):
        return value
    raise ValueError("The portable playlist contains an invalid source identifier.")


def foreign_path(value, *, allow_root=False):
    if not isinstance(value, str) or not 0 < len(value) <= 4096 or any(ord(char) < 32 for char in value):
        raise ValueError("The portable playlist contains an invalid file path.")
    windows = PureWindowsPath(value)
    path = windows if windows.is_absolute() else PurePosixPath(value)
    if not path.is_absolute() or ".." in path.parts or (not allow_root and path == path.parent):
        raise ValueError("Portable playlists require absolute paths for local files.")
    return path


def radio_address(value):
    if not isinstance(value, str):
        return ""
    try:
        parts = urlsplit(value)
        if (len(value) <= 2048 and parts.scheme in ("http", "https") and parts.hostname
                and parts.username is None and not parts.query and not parts.fragment and parts.port != 0
                and not any(ch.isspace() or ord(ch) < 32 for ch in value)):
            return value
    except (TypeError, ValueError):
        pass
    return ""


def directory_key(value):
    try:
        return str(UUID(value))
    except (ValueError, TypeError, AttributeError):
        return ""


def read_entry(row):
    if not isinstance(row, dict):
        raise ValueError("The portable playlist contains an invalid entry.")
    source = row.get("source")
    entry = {"source": source, "title": text(row.get("title")) or "Untitled",
             "artist": text(row.get("artist")), "album": text(row.get("album"))}
    if source == "local":
        entry["path"] = str(foreign_path(row.get("path")))
        if row.get("cue"):
            number = row.get("number")
            if type(number) is not int or not 1 <= number <= 999:
                raise ValueError("The portable playlist contains an invalid CUE track number.")
            entry.update(cue=str(foreign_path(row["cue"])), number=number)
    elif source in ("audius", "jamendo", "server"):
        entry["id"] = identifier(row.get("id"))
        if source == "server":
            entry.update(server=identifier(row.get("server")), server_name=text(row.get("server_name")) or "Music server")
    elif source == "radio":
        # Directory IDs survive relay changes. Only public, query-free manual addresses travel with a list.
        entry.update(directory=directory_key(row.get("directory")), url=radio_address(row.get("url") or ""))
    else:
        raise ValueError("The portable playlist contains an unsupported source.")
    return entry


def load_playlist(path):
    data = read_document(path)
    if (not isinstance(data, dict) or data.get("format") != FORMAT
            or type(data.get("version")) is not int or data["version"] != 1):
        raise ValueError("Choose a version 1 Stoctave playlist.")
    rows = data.get("entries")
    if not isinstance(rows, list) or len(rows) > MAX_ENTRIES:
        raise ValueError("The portable playlist contains too many entries or an invalid entry list.")
    return PortablePlaylist(text(data.get("name")) or "Imported playlist", tuple(map(read_entry, rows)))


def read_document(path):
    with Path(path).open("rb") as source:
        raw = source.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("The portable playlist exceeds the file size limit.")
    try:
        return json.loads(raw)
    except (ValueError, UnicodeError, RecursionError):
        raise ValueError("The portable playlist is not valid JSON.") from None


def write_playlist(catalog, key, name, destination, stopped):
    entries = []
    for offset in range(0, MAX_ENTRIES + PAGE, PAGE):
        if stopped():
            return False
        tracks = catalog.tracks(playlist=key, offset=offset, limit=PAGE)
        for track in tracks:
            props = dict(title=track.title, artist=track.artist, album=track.album)
            if track.live:
                directory, _ = catalog.station_links(track.id)
                props.update(source="radio", directory=directory, url=radio_address(track.path) if not directory else "")
            elif track.server_id in ("audius", "jamendo"):
                props.update(source=track.server_id, id=track.remote_id)
            elif track.server_id:
                props.update(source="server", id=track.remote_id, server=track.server_id.removeprefix(UNLINKED),
                             server_name=track.server_name)
            else:
                props.update(source="local", path=track.path)
                if track.cue_path:
                    props.update(cue=track.cue_path, number=track.number)
            entries.append(read_entry(props))
            if len(entries) > MAX_ENTRIES:
                raise ValueError("The portable playlist exceeds the entry limit.")
        if len(tracks) < PAGE:
            break
    return write_document(destination, dict(format=FORMAT, version=1, name=name[:250], entries=entries), stopped)


def write_document(destination, data, stopped):
    target = Path(destination)
    blob = json.dumps(data, ensure_ascii=False, indent=2)
    encoded = (blob + "\n").encode("utf-8")
    if len(encoded) > MAX_BYTES:
        raise ValueError("The portable playlist exceeds the file size limit.")
    staging = None
    try:
        with NamedTemporaryFile(dir=target.parent, prefix=".stoctave-", delete=False) as output:
            staging = Path(output.name)
            output.write(encoded)
        if stopped():
            return False
        staging.replace(target)
    finally:
        if staging is not None:
            staging.unlink(missing_ok=True)
    return True


def remap(value, folders):
    path = foreign_path(value)
    for origin, target in folders:
        if type(origin) is type(path) and path.is_relative_to(origin):
            return str(Path(target).joinpath(*path.relative_to(origin).parts).resolve())
    local = Path(str(path))
    return str(local.resolve()) if local.is_absolute() else str(path)


def local_entry(entry, folders):
    source = remap(entry["path"], folders)
    cue = remap(entry["cue"], folders) if entry.get("cue") else ""
    key = f"{cue}#sonora-track={entry['number']:02d}" if cue else source
    return key, source, cue


def media_to_scan(playlist, folders, stopped):
    found, unavailable = set(), []
    for entry in playlist.entries:
        if stopped():
            break
        if entry["source"] == "local":
            _, source, cue = local_entry(entry, folders)
            media = Path(cue or source)
            if (media.is_absolute() and media.suffix.casefold() in AUDIO | {".cue"}
                    and path_status(media) == AVAILABLE):
                found.add(str(media))
            else:
                unavailable.append(cue or source)
    return sorted(found), tuple(dict.fromkeys(unavailable))


def insert_track(db, key, entry, *, missing=0, source="", cue="", server="", remote=""):
    db.execute("""INSERT INTO tracks(path,mtime,size,title,artist,album,album_artist,genre,year,disc,number,
        duration,codec,rate,depth,channels,bitrate,artwork,added,missing,source_path,cue_path,server_id,remote_id)
        VALUES(?,0,0,?,?,?,?, '', '',0,?,0,'',0,0,0,0,'',?,?,?,?,?,?) ON CONFLICT(path) DO NOTHING""",
        (key, entry["title"], entry["artist"], entry["album"], entry["artist"], entry.get("number", 0),
         time.time_ns(), missing, source, cue, server, remote))
    return db.execute("SELECT id FROM tracks WHERE path=?", (key,)).fetchone()[0]


def add_station(db, entry):
    directory, address = entry["directory"], entry["url"]
    if directory:
        cataloged = db.execute("SELECT id FROM radio_stations WHERE directory_id=? ORDER BY id LIMIT 1", (directory,)).fetchone()
        if cataloged:
            db.execute("UPDATE radio_stations SET saved=1 WHERE id=?", cataloged)
            return -cataloged[0]
    if not address:
        token = directory or hashlib.sha256(entry["title"].encode()).hexdigest()
        address = NO_RADIO_ADDRESS + token
    db.execute("""INSERT INTO radio_stations(url,name,saved,directory_id) VALUES(?,?,1,?)
        ON CONFLICT(url) DO UPDATE SET saved=1,directory_id=coalesce(nullif(radio_stations.directory_id,''),excluded.directory_id)""",
        (address, entry["title"], directory))
    return -db.execute("SELECT id FROM radio_stations WHERE url=?", (address,)).fetchone()[0]


def import_playlist(catalog, playlist, folders, links, stopped):
    mapped = []
    for entry in playlist.entries:
        if stopped():
            return None
        mapped.append(local_entry(entry, folders) if entry["source"] == "local" else None)
    with closing(catalog.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        key = db.execute("INSERT INTO playlists(name) VALUES (?)", (playlist.name,)).lastrowid
        resolved = {}
        for position, entry in enumerate(playlist.entries):
            if stopped():
                db.rollback()
                return None
            source = entry["source"]
            if source == "local":
                path, media, cue = mapped[position]
                track = insert_track(db, path, entry, missing=OFFLINE, source=media if cue else "", cue=cue)
            elif source == "radio":
                track = add_station(db, entry)
            else:
                remote = entry["id"]
                server = source
                if source == "server":
                    reference = entry["server"]
                    if reference not in resolved:
                        target = links.get(reference, reference)
                        configured = db.execute("SELECT id FROM music_servers WHERE id=? AND id<>'audius'", (target,)).fetchone()
                        if not configured:
                            target = UNLINKED + reference
                            db.execute("INSERT OR IGNORE INTO portable_servers(id,name) VALUES(?,?)",
                                       (target, entry["server_name"]))
                        resolved[reference] = target
                    server = resolved[reference]
                elif source == "audius":
                    from .audius import PROFILE
                    db.execute("INSERT OR IGNORE INTO music_servers(id,name,url,username) VALUES(?,?,?,?)",
                               (PROFILE.id, PROFILE.name, PROFILE.url, PROFILE.username))
                path = f"sonora-server:{server}/{quote(remote, safe='')}"
                track = insert_track(db, path, entry, server=server, remote=remote)
            db.execute(PLAYLIST_INSERT, catalog.playlist_entry(key, track, position))
        return key
