"""Saved Internet radio stations and song bookmarks."""
import re
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QInputDialog, QLineEdit, QListWidget, QListWidgetItem
from PySide6.QtCore import Qt

from .ui import button, label, stack


def station_url(value):
    value = value.strip() if isinstance(value, str) else ""
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        parsed = None
    if (not parsed or parsed.scheme not in ("http", "https") or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or len(value) > 2048 or any(character.isspace() or ord(character) < 32 for character in value)
            or port == 0):
        raise ValueError("Enter an HTTP or HTTPS stream URL without credentials.")
    return urlunsplit(parsed._replace(fragment=""))


PLAYLIST_SUFFIXES = (".pls", ".m3u", ".m3u8")


class StationRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, station_url(newurl))


def stream_candidates(url, open_url=None, *, inspect=False):
    """Resolve a station playlist, including links without a file extension."""
    is_playlist = urlsplit(url).path.casefold().endswith(PLAYLIST_SUFFIXES)
    if not is_playlist and not inspect:
        return [url]
    opener = open_url or build_opener(StationRedirect()).open
    try:
        with opener(Request(url, headers={"User-Agent": "Sonora music player"}), timeout=5) as reply:
            resolved = station_url(reply.geturl())
            content = reply.headers.get_content_type()
            if content == "text/html":
                raise ValueError("This address opens a web page. Enter the station’s audio or playlist URL.")
            playlist_type = content in ("audio/x-scpls", "audio/x-mpegurl", "audio/mpegurl",
                                        "application/vnd.apple.mpegurl", "application/x-mpegurl",
                                        "application/pls+xml")
            if not (is_playlist or playlist_type or content == "text/plain"):
                return [resolved]
            data = reply.read(65537)
    except HTTPError as error:
        with error:
            raise ValueError(f"The station returned HTTP {error.code}.") from None
    except URLError as error:
        from ssl import SSLCertVerificationError

        if isinstance(error.reason, SSLCertVerificationError):
            raise ValueError("The station’s HTTPS certificate could not be verified.") from None
        raise ValueError("The station server could not be reached.") from None
    if len(data) > 65536:
        raise ValueError("The station playlist is too large.")
    lines = data.decode("utf-8-sig", errors="replace").splitlines()
    if any(line.lstrip().startswith("#EXT-X-") for line in lines):
        return [resolved]
    if lines and lines[0].strip().casefold() == "[playlist]":
        files = [match[1] for line in lines if (match := re.match(r"(?i)File[0-9]+\s*=\s*(.+)", line.strip()))]
    else:
        files = [line for line in lines if line.strip() and not line.lstrip().startswith("#")]
    candidates = []
    for item in files:
        item = item.strip()
        if any(char in item for char in "<>"):
            continue
        try:
            candidate = station_url(urljoin(resolved, item))
        except ValueError:
            continue
        if candidate not in candidates and candidate != resolved:
            candidates.append(candidate)
        if len(candidates) == 5:
            break
    if not candidates:
        raise ValueError("This station playlist has no playable URLs.")
    return candidates


def ask_station(host, *, saved=False):
    caption = host.text("Enter a direct audio stream or station playlist URL (HTTP or HTTPS).")
    value, accepted = QInputDialog.getText(host, host.text("Open stream URL"), caption)
    if not accepted:
        return None
    try:
        url = station_url(value)
    except ValueError as exc:
        host.notify(str(exc))
        return None
    name = urlsplit(url).hostname
    if saved:
        value, accepted = QInputDialog.getText(host, host.text("Save station"), host.text("Station name"), text=name)
        if not accepted:
            return None
        name = " ".join(value.split())[:150] or name
    return host.db.station(url, name, saved=saved)


def saved_stations(host):
    dialog = QDialog(host)
    dialog.setWindowTitle(host.text("Saved stations"))
    dialog.resize(520, 345)
    layout = stack(dialog, margins=15, spacing=8)
    layout.addWidget(label(host.text("Stations play live until you stop them or choose Next."), "muted"))
    listing = QListWidget()
    layout.addWidget(listing, 1)
    actions = stack(horizontal=True, spacing=6)
    layout.addLayout(actions)

    def refresh():
        listing.clear()
        for track in host.db.stations():
            item = QListWidgetItem(("★  " if track.favorite else "") + track.title)
            item.setData(Qt.ItemDataRole.UserRole, track.id)
            listing.addItem(item)
        if listing.count():
            listing.setCurrentRow(0)

    def add():
        if ask_station(host, saved=True) is not None:
            refresh()

    def use(queued=False):
        if item := listing.currentItem():
            key = item.data(Qt.ItemDataRole.UserRole)
            if queued:
                host.insert_in_queue([key], len(host.queue.upcoming))
            else:
                host.play_track(key)
            dialog.accept()

    def remove():
        if item := listing.currentItem():
            host.db.write("UPDATE radio_stations SET saved=0,favorite=0 WHERE id=?",
                          (-item.data(Qt.ItemDataRole.UserRole),))
            host.reload_current()
            refresh()

    for title, action in (("Play", use), ("Add to queue", lambda: use(True)), ("Add station…", add),
                          ("Remove from saved stations", remove)):
        actions.addWidget(button(host.text(title), action, style="flat"))
    listing.itemActivated.connect(lambda _: use())
    refresh()
    dialog.exec()


def radio_bookmarks(host):
    dialog = QDialog(host)
    dialog.setWindowTitle(host.text("Radio bookmarks"))
    dialog.resize(520, 325)
    layout = stack(dialog, margins=15, spacing=8)
    listing = QListWidget()
    bookmarks = host.db.query("""SELECT b.title,b.artist,s.name FROM radio_bookmarks b
        JOIN radio_stations s ON s.id=b.station ORDER BY heard_at DESC LIMIT 400""")
    listing.addItems([" · ".join(filter(None, row)) for row in bookmarks])
    listing.setSelectionMode(QListWidget.SelectionMode.NoSelection)
    layout.addWidget(listing)
    layout.addWidget(button(host.text("Close"), dialog.accept))
    dialog.exec()


def discover_radio(host):
    from .lookup import choose, fetch
    from .online import OnlineClient

    dialog = QDialog(host)
    dialog.setWindowTitle(host.text("Find Internet radio"))
    layout = stack(dialog, margins=15, spacing=8)
    form = QFormLayout()
    layout.addLayout(form)
    inputs = {}
    for key, caption in (("name", "Station name"), ("country", "Country"), ("language", "Language"), ("tag", "Genre")):
        entry = QLineEdit()
        entry.setMaxLength(100)
        form.addRow(host.text(caption), entry)
        inputs[key] = entry
    options = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
    options.addButton(host.text("Search Radio Browser"), QDialogButtonBox.ButtonRole.AcceptRole)
    options.accepted.connect(dialog.accept)
    options.rejected.connect(dialog.reject)
    layout.addWidget(options)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return
    if not hasattr(host, "online_client"):
        host.online_client = OnlineClient()
    criteria = {key: option.text() for key, option in inputs.items()}
    results = fetch(host, "Radio Browser", lambda stop: host.online_client.stations(criteria, stop))
    if results is None:
        return
    selected = choose(host, "Choose a station to play", [row[2] for row in results])
    if selected is None:
        return
    key, name, _, links = results[selected]
    valid = []
    for link in links:
        try:
            valid.append(station_url(link))
        except ValueError:
            continue
    if not valid:
        value = fetch(host, "Radio Browser", lambda stop: host.online_client.station_stream(key, stop))
        if not value:
            return
        try:
            valid = [station_url(value)]
        except ValueError as exc:
            host.notify(str(exc))
            return
    host.play_track(host.db.station(valid[0], name, directory_id=key, alternate=valid[1] if len(valid) > 1 else ""))
