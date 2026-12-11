"""Public recommendations and explicitly opened external album or show links."""
from __future__ import annotations

from urllib.parse import quote, urlsplit, urlunsplit
from uuid import UUID

from .listenbrainz import ListenBrainz
from .online import LookupError, text_field


def bookmark(value):
    value = value.strip()
    try:
        url = urlsplit(value)
        if (url.scheme != "https" or url.username or url.password or url.port is not None
                or len(value) > 2048 or any(char.isspace() or char == "\\" for char in value)):
            raise ValueError
        host = url.hostname or ""
        path = [part for part in url.path.split("/") if part]
        if host.endswith(".bandcamp.com") and len(path) == 2 and path[0] == "album":
            provider = "Bandcamp"
        elif host in ("mixcloud.com", "www.mixcloud.com") and len(path) == 2:
            provider = "Mixcloud"
        else:
            raise ValueError
        return provider, urlunsplit(("https", host, "/" + "/".join(path) + "/", "", ""))
    except ValueError:
        raise LookupError("Enter an HTTPS link to a Bandcamp album or a Mixcloud show.") from None


def reference(value, host, kind):
    if isinstance(value, str):
        value = [value]
    for item in value[:8] if isinstance(value, list) else ():
        if not isinstance(item, str):
            continue
        parts = item.split("/")
        if parts[:4] == ["https:", "", host, kind] and len(parts) == 5:
            try:
                return str(UUID(parts[-1]))
            except ValueError:
                continue
    return ""


def created_for(account, canceled, service=None):
    if not (account := text_field(account, 200)):
        return []
    api = service or ListenBrainz()
    result = api.request(f"/user/{quote(account, safe='')}/playlists/createdfor?count=12", None, canceled)
    rows = result.get("playlists")
    playlists = []
    for item in rows[:12] if isinstance(rows, list) else ():
        playlist = item.get("playlist") if isinstance(item, dict) else None
        if isinstance(playlist, dict) and (key := reference(playlist.get("identifier"), "listenbrainz.org", "playlist")):
            playlists.append((key, text_field(playlist.get("title")) or key))
    return playlists


def recommendations(identity, catalog, canceled, service=None):
    api = service or ListenBrainz()
    result = api.request(f"/playlist/{UUID(identity)}", None, canceled)
    playlist = result.get("playlist")
    items = playlist.get("track") if isinstance(playlist, dict) else None
    if not isinstance(items, list):
        raise LookupError("ListenBrainz did not return a recommendation playlist.")
    rows = []
    for item in items[:40]:
        if canceled.is_set():
            break
        if not isinstance(item, dict) or not (title := text_field(item.get("title"))):
            continue
        artist = text_field(item.get("creator"))
        recording = reference(item.get("identifier"), "musicbrainz.org", "recording")
        matching = catalog.query("""SELECT t.id FROM online_details d JOIN tracks t ON t.id=d.track
            WHERE d.recording_id=? AND t.missing=0 ORDER BY t.server_id<>'',t.id LIMIT 1""", (recording,)) if recording else []
        local_id = matching[0][0] if matching else None
        if local_id is None and artist:
            search = '"' + title.replace('"', " ") + '"'
            tracks = catalog.tracks(search=search, limit=24)
            candidates = [track for track in tracks if not track.missing and track.title.casefold() == title.casefold()
                          and track.artist.casefold() == artist.casefold()]
            if candidates:
                local_id = min(candidates, key=lambda track: (bool(track.server_id), track.id)).id
        rows.append((title, artist, recording, local_id))
    return rows
