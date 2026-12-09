"""Saved Internet radio stations and song bookmarks."""
import re
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QInputDialog, QLineEdit, QListWidget, QListWidgetItem
from PySide6.QtCore import Qt

from .ui import button, label, stack


def station_url(value):
    value = value.strip()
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


def stream_candidates(url, open_url=None):
    """Unwrap station playlists and leave adaptive HLS playlists to GStreamer."""
    if not urlsplit(url).path.casefold().endswith(PLAYLIST_SUFFIXES):
        return [url]
    with (open_url or urlopen)(Request(url, headers={"User-Agent": "Sonora music player"}), timeout=5) as reply:
        data = reply.read(65537)
        resolved = station_url(reply.geturl())
    if len(data) > 65536:
        raise ValueError("The station playlist is too large.")
    text = data.decode("utf-8-sig", errors="replace")
    if any(line.startswith("#EXT-X-") for line in text.splitlines()):
        return [resolved]
    if text.lstrip().casefold().startswith("[playlist]"):
        files = re.findall(r"(?im)^File\d+\s*=\s*(.+)$", text)
    else:
        files = [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    candidates = []
    for item in files:
        try:
            candidate = station_url(urljoin(resolved, item.strip()))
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
    value, accepted = QInputDialog.getText(host, host.text("Open stream URL"), host.text("HTTP or HTTPS audio stream"))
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
    key, name, _, direct = results[selected]
    value = direct or fetch(host, "Radio Browser", lambda stop: host.online_client.station_stream(key, stop))
    if not isinstance(value, str):
        return
    try:
        url = station_url(value)
    except ValueError as exc:
        host.notify(str(exc))
        return
    host.play_track(host.db.station(url, name))
