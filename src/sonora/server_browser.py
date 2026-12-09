"""On-demand music server sign-in and browsing."""
from __future__ import annotations

from uuid import uuid4

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QSize, Qt, QTimer
from PySide6.QtGui import QImageReader
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QGridLayout, QLineEdit,
                               QListWidget, QListWidgetItem, QWidget)

from .library import MusicServer
from .lookup import choose, fetch
from .navidrome import SERVER_PAGE, Subsonic, remote_text, server_url
from .online import LookupError
from .server_credentials import password_for
from .ui import TrackModel, WheelScroll, button, chosen, label, stack, table


def sign_in(host, profile=None):
    dialog = QDialog(host)
    dialog.setWindowTitle(host.text("Sign in to music server" if profile else "Connect music server"))
    layout = stack(dialog, margins=16, spacing=9)
    form = QFormLayout()
    name = QLineEdit()
    url = QLineEdit()
    url.setPlaceholderText("https://music.example.org")
    user = QLineEdit()
    secret = QLineEdit()
    secret.setEchoMode(QLineEdit.EchoMode.Password)
    if profile is None:
        form.addRow(host.text("Server name"), name)
        form.addRow(host.text("Server address"), url)
        form.addRow(host.text("Username"), user)
    else:
        identity = label(f"{profile.name} · {profile.username}", "muted")
        identity.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(identity)
    form.addRow(host.text("Password"), secret)
    layout.addLayout(form)
    remember = QCheckBox(host.text("Remember in system credential store"))
    layout.addWidget(remember)
    status = label("", "muted")
    status.setWordWrap(True)
    layout.addWidget(status)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)

    def submit():
        nonlocal client
        if not secret.text():
            status.setText(host.text("Enter the server password."))
            return
        target = profile
        if target is None:
            try:
                address = server_url(url.text())
            except LookupError as error:
                status.setText(host.text(str(error)))
                return
            if not name.text().strip() or not user.text().strip():
                status.setText(host.text("Enter a name and username for this server."))
                return
            target = MusicServer(uuid4().hex, name.text().strip(), address, user.text().strip())
        candidate = Subsonic(target, secret.text())
        dialog.setEnabled(False)
        try:
            connection = fetch(host, "Music server", lambda stop: candidate.request("ping", stop))
        finally:
            dialog.setEnabled(True)
        if connection is not None:
            client = candidate
            dialog.accept()
        else:
            status.setText(host.text("Could not connect. Check the server address and sign-in, then retry."))

    for entry in (name, url, user, secret):
        entry.setMaxLength(1024)
    buttons.accepted.connect(submit)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    client = None
    if dialog.exec() != QDialog.DialogCode.Accepted or client is None:
        return None
    secret.clear()
    password = client.password
    profile = host.db.save_music_server(client.profile)
    host.server_passwords[profile] = password
    if remember.isChecked():
        saved = fetch(host, "Music server", lambda _stop: password_for(profile, password) is True)
        if saved is False:
            host.notify(host.text("The password is available for this session. The system store was unavailable."))
    return Subsonic(profile, password)


def browse_servers(host, *, connect=False, server_id="", album_id=""):
    profiles = host.db.music_servers()
    if connect or not profiles:
        client = sign_in(host)
    else:
        profile = next((profile for profile in profiles if profile.id == server_id), None)
        if profile is None:
            names = [f"{item.name} · {item.username} · {item.url}" for item in profiles]
            index = choose(host, "Music servers", names)
            if index is None:
                return
            profile = profiles[index]
        password = host.server_passwords.get(profile)
        if password is None:
            password = fetch(host, "Music server", lambda _stop: password_for(profile))
        client = Subsonic(profile, password) if password else sign_in(host, profile)
        if client:
            host.server_passwords[client.profile] = client.password
    if client:
        browser = ServerBrowser(host, client, album_id)
        browser.exec()
        browser.deleteLater()


class ServerBrowser(QDialog):
    def __init__(self, host, client, album_id, *, discovery=False):
        super().__init__(host)
        self.host, self.client = host, client
        self.discovery = discovery
        self.setWindowTitle(host.text("Discover on Audius" if discovery else "Music servers"))
        self.resize(750, 540)
        bounds = host.screen().availableGeometry()
        self.resize(min(self.width(), bounds.width() - 24), min(self.height(), bounds.height() - 64))
        layout = stack(self, margins=16, spacing=8)
        source = label(client.profile.name, "section")
        source.setTextFormat(Qt.TextFormat.PlainText)
        source.setToolTip(client.profile.url)
        layout.addWidget(source)
        tabs = QWidget()
        row = stack(tabs, horizontal=True, spacing=5)
        self.tabs = {}
        for name in (() if discovery else ("Albums", "Artists", "Search")):
            control = button(host.text(name), lambda page=name: self.change_page(page), style="nav")
            row.addWidget(control)
            self.tabs[name] = control
        row.addStretch()
        if not discovery:
            row.addWidget(button(host.text("Sign in…"), self.sign_in_again, style="flat"))
        if not discovery:
            layout.addWidget(tabs)
        self.search_row = QWidget()
        query_tools = stack(self.search_row, horizontal=True, spacing=6)
        self.query = QLineEdit()
        self.query.setPlaceholderText(host.text("Search Audius" if discovery else "Search songs on this server"))
        self.query.setMaxLength(250)
        self.query.returnPressed.connect(self.submit_search)
        self.search_button = button(host.text("Search Audius" if discovery else "Search"), self.submit_search, style="primary")
        self.search_button.setAutoDefault(False)
        query_tools.addWidget(self.query, 1)
        query_tools.addWidget(self.search_button)
        layout.addWidget(self.search_row)
        self.heading = label("", "caption")
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.heading)
        body = QWidget()
        self.results = stack(body, spacing=5)
        layout.addWidget(body, 1)
        self.status = label("", "muted")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        footer = QWidget()
        row = stack(footer, horizontal=True, spacing=5)
        self.back = button(host.text("Back"), self.go_back, style="flat")
        self.previous = button(host.text("Previous page"), lambda: self.step(-1), style="flat")
        self.forward = button(host.text("Next page"), lambda: self.step(1), style="flat")
        for control in (self.back, self.previous, self.forward):
            row.addWidget(control)
        row.addStretch()
        retry = button(host.text("Retry"), self.refresh, style="flat")
        close = button(host.text("Close"), self.accept, style="flat")
        for control in (self.back, self.previous, self.forward, retry, close, *self.tabs.values()):
            control.setAutoDefault(False)
        row.addWidget(retry)
        row.addWidget(close)
        layout.addWidget(footer)
        self.history = []
        self.loading = False
        self.page = ("Album", {"id": album_id}, "", 0) if album_id else ("Search" if discovery else "Albums", {}, "", 0)
        # Schedule the initial request after the browser is visible.
        QTimer.singleShot(0, self, self.refresh)

    def text(self, message):
        return self.host.text(message)

    def notify(self, message):
        self.status.setText(self.text(message))

    def submit_search(self):
        phrase = self.query.text().strip()
        if phrase:
            self.change_page("Search", search=phrase)
        else:
            self.notify("Enter a track title or artist. Try “chill” on Audius." if self.discovery
                        else "Enter a title, artist or album to search.")
            self.query.setFocus()

    def change_page(self, page, item=None, search=""):
        if self.loading:
            return
        if page == "Search" and not search and self.page[0] == "Search":
            self.query.setFocus()
            return
        if page != "Search" or self.page[0] != "Search":
            self.history.append(self.page)
        if page == "Search" and not search and self.page[0] != "Search":
            search = self.query.text().strip()
        self.page = page, item or {}, search, 0
        self.refresh()

    def go_back(self):
        if self.history:
            self.page = self.history.pop()
            self.refresh()

    def step(self, delta):
        page, item, search, offset = self.page
        self.page = page, item, search, max(0, offset + delta * SERVER_PAGE)
        self.refresh()

    def sign_in_again(self):
        if client := sign_in(self.host, self.client.profile):
            self.client = client
            self.refresh()

    def refresh(self):
        if self.loading:
            return
        self.loading = True
        self.notify("")
        self.host.empty(self.results)
        page, item, search, offset = self.page
        for name, tab in self.tabs.items():
            chosen(tab, page == name)
        self.search_row.setVisible(page == "Search")
        self.heading.setText(remote_text(item, "name") or self.text(page))
        self.back.setEnabled(bool(self.history))
        self.previous.setEnabled(offset > 0)
        self.forward.setEnabled(False)
        try:
            if page == "Search" and not search:
                self.query.setFocus()
                self.notify("Enter a track title or artist. Try “chill” on Audius." if self.discovery
                            else "Enter a title, artist or album to search.")
                return
            items = fetch(self, "Audius" if self.discovery else "Music server", lambda stop: self.client.browse(
                stop, page, offset, key=remote_text(item, "id"), query=search))
            if items is None:
                return
            self.forward.setEnabled(len(items) > SERVER_PAGE)
            if self.discovery:
                self.heading.setText(search)
            hidden_matches = any(item is None for item in items[:SERVER_PAGE])
            items = [item for item in items[:SERVER_PAGE] if item is not None]
            if not items:
                if self.discovery:
                    self.notify("These Audius matches are unavailable for public playback." if hidden_matches
                                else "No tracks matched on Audius. Try a different title or artist.")
                else:
                    self.notify("No results on this music server.")
            elif page in ("Album", "Search"):
                self.show_tracks(items, item)
            else:
                self.show_groups(items, "Artist" if page == "Artists" else "Album")
        finally:
            self.loading = False

    def show_groups(self, results, category):
        listing = QListWidget()
        listing.setWordWrap(True)
        listing.setTextElideMode(Qt.TextElideMode.ElideRight)
        for data in results:
            entry = QListWidgetItem(" · ".join(filter(None, (remote_text(data, "name"), remote_text(data, "artist")))))
            entry.setData(Qt.ItemDataRole.UserRole, data)
            listing.addItem(entry)
        listing.setCurrentRow(0)
        listing.itemActivated.connect(lambda entry: self.change_page(category, entry.data(Qt.ItemDataRole.UserRole)))
        self.results.addWidget(listing, 1)
        WheelScroll(listing, self.host.motion_enabled)
        self.results.addWidget(button(self.text("Open selected"), lambda: listing.itemActivated.emit(listing.currentItem())
                                      if listing.currentItem() is not None else None))

    def show_tracks(self, items, album):
        profile = self.client.profile
        tracks = self.host.db.server_tracks(profile, items, album)
        model = TrackModel(lambda offset, limit, count=False: len(tracks) if count else tracks[offset:offset + limit],
                           self.host.art, self.host.colors(), active=self.host.queue.current, translate=self.text,
                           album_view=self.page[0] == "Album")
        listing = table(model, self.host.settings.get("density") == "Compact")
        model.setParent(listing)
        listing.activated.connect(lambda index: self.host.play_track(tracks[index.row()].id))
        listing.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        listing.customContextMenuRequested.connect(lambda point: self.host.track_menu(listing, model, point))
        WheelScroll(listing, self.host.motion_enabled)
        self.results.addWidget(listing, 1)
        def selection(action):
            keys = [tracks[index.row()].id for index in sorted(listing.selectionModel().selectedRows(),
                                                               key=lambda index: index.row())]
            if keys:
                action(keys)
                model.set_active(self.host.queue.current)

        toolbar = QGridLayout()
        actions = [
            ("Play", lambda: selection(lambda keys: self.host.play_track(keys[0]))),
            ("Play next", lambda: selection(lambda keys: self.host.enqueue(keys, True))),
            ("Add to queue", lambda: selection(self.host.enqueue)),
            ("Track details", lambda: selection(self.open_details)),
        ]
        if self.page[0] == "Album" and tracks[0].remote_cover:
            actions.append(("Load cover", lambda: self.fetch_cover(tracks[0].remote_cover, items, album)))
        for index, (title, action) in enumerate(actions):
            control = button(self.text(title), action, style="flat")
            control.setAutoDefault(False)
            toolbar.addWidget(control, index // 3, index % 3)
        self.results.addLayout(toolbar)
        listing.selectRow(0)

    def open_details(self, keys):
        self.accept()
        self.host.navigate("Track", keys[0])

    def fetch_cover(self, cover_id, items, album):
        host = self.host
        profile = self.client.profile
        if host.db.set_server_cover(profile.id, cover_id):
            host.empty(self.results)
            self.show_tracks(items, album)
            return
        data = fetch(self, "Music server", lambda stop: self.client.request(
            "getCoverArt", stop, cover=True, id=cover_id, size=256))
        if data is None:
            return
        source = QBuffer()
        source.setData(QByteArray(data))
        source.open(QIODevice.OpenModeFlag.ReadOnly)
        reader = QImageReader(source)
        size = reader.size()
        if not size.isValid() or size.width() * size.height() > 4_000_000:
            self.notify("The music server returned an invalid cover.")
            return
        reader.setScaledSize(size.scaled(QSize(256, 256), Qt.AspectRatioMode.KeepAspectRatio))
        image = reader.read()
        target = QBuffer()
        target.open(QIODevice.OpenModeFlag.WriteOnly)
        if image.isNull() or not image.save(target, "PNG"):
            self.notify("The music server returned an invalid cover.")
            return
        art = host.db.store_artwork(bytes(target.data()))
        host.db.set_server_cover(profile.id, cover_id, art)
        host.reload_current()
        host.empty(self.results)
        self.show_tracks(items, album)
