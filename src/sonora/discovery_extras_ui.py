"""Explore bookmarks and on-demand ListenBrainz recommendations."""
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog, QInputDialog, QListWidget, QListWidgetItem, QWidget

from .discovery_extras import bookmark, created_for, recommendations
from .lookup import choose, fetch
from .online import LookupError
from .ui import ActionGrid, WheelScroll, button, label, stack


class LinksPage(QWidget):
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.rows = None
        layout = stack(self, spacing=9)
        hint = label(host.text("Save Bandcamp albums and Mixcloud shows to open in your browser."), "muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.listing = QListWidget()
        self.listing.setAccessibleName(host.text("External bookmarks"))
        self.listing.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.listing.setWordWrap(True)
        self.listing.itemActivated.connect(self.open)
        WheelScroll(self.listing, host.motion_enabled)
        layout.addWidget(self.listing, 1)
        layout.addWidget(ActionGrid([button(host.text("Save link…"), self.add, style="primary"),
                                      button(host.text("Open in browser"), self.open, style="flat"),
                                      button(host.text("Remove link"), self.remove, style="flat"),
                                      button(host.text("ListenBrainz recommendations…"), lambda: show_recommendations(host),
                                             style="flat")]))
        self.refresh_local()

    def refresh_local(self):
        rows = self.host.db.query("SELECT id,provider,title,url FROM external_bookmarks ORDER BY id DESC LIMIT 500")
        if self.rows == rows:
            return
        self.rows = rows
        selected = self.listing.currentItem()
        selected_key = selected.data(Qt.ItemDataRole.UserRole)[0] if selected else None
        self.listing.clear()
        for key, provider, title, url in rows:
            item = QListWidgetItem(f"{title} · {provider}")
            item.setData(Qt.ItemDataRole.UserRole, (key, url))
            item.setToolTip(url)
            self.listing.addItem(item)
        self.listing.setCurrentRow(next((i for i, row in enumerate(rows) if row[0] == selected_key), 0))

    def add(self):
        host = self.host
        value, accepted = QInputDialog.getText(self, host.text("Save external link"), host.text("Bandcamp or Mixcloud URL"))
        if not accepted:
            return
        try:
            provider, url = bookmark(value)
        except LookupError as error:
            host.notify(str(error))
            return
        title, accepted = QInputDialog.getText(self, host.text("Save external link"), host.text("Display name"))
        if accepted and (title := title.strip()[:150]):
            host.db.write("""INSERT INTO external_bookmarks(provider,title,url) VALUES(?,?,?)
                ON CONFLICT(url) DO UPDATE SET title=excluded.title""", (provider, title, url))
            self.refresh_local()

    def open(self, *_):
        if item := self.listing.currentItem():
            try:
                _, url = bookmark(item.data(Qt.ItemDataRole.UserRole)[1])
            except LookupError as error:
                self.host.notify(str(error))
                return
            QDesktopServices.openUrl(QUrl(url))

    def remove(self):
        if item := self.listing.currentItem():
            self.host.db.write("DELETE FROM external_bookmarks WHERE id=?", (item.data(Qt.ItemDataRole.UserRole)[0],))
            self.refresh_local()


def show_recommendations(host):
    account, accepted = QInputDialog.getText(host, host.text("ListenBrainz recommendations"),
                                            host.text("ListenBrainz username for public playlists"))
    if not accepted or not account.strip():
        return
    playlists = fetch(host, "ListenBrainz", lambda stop: created_for(account, stop))
    if playlists is None:
        return
    picked = choose(host, "Choose a recommendation playlist", [title for _, title in playlists])
    if picked is None:
        return
    identity, title = playlists[picked]
    rows = fetch(host, "ListenBrainz", lambda stop: recommendations(identity, host.db, stop))
    if rows is None:
        return
    if not rows:
        host.notify("This recommendation playlist has no tracks to show.")
        return
    dialog = QDialog(host)
    dialog.setWindowTitle(host.text("ListenBrainz recommendations"))
    dialog.resize(610, 415)
    layout = stack(dialog, margins=16, spacing=10)
    heading = label(title, "heading")
    heading.setTextFormat(Qt.TextFormat.PlainText)
    heading.setWordWrap(True)
    layout.addWidget(heading)
    listing = QListWidget()
    listing.setWordWrap(True)
    listing.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    WheelScroll(listing, host.motion_enabled)
    for song, artist, _, key in rows:
        source = host.text("Library match" if key else "External link")
        listing.addItem(" · ".join(part for part in (song, artist, source) if part))
    layout.addWidget(listing, 1)

    def open_selected(*_):
        row = listing.currentRow()
        if row >= 0:
            _, _, recording, key = rows[row]
            if key:
                host.play_track(key)
            else:
                link = f"https://musicbrainz.org/recording/{recording}" if recording else f"https://listenbrainz.org/playlist/{identity}"
                QDesktopServices.openUrl(QUrl(link))

    def queue_selected():
        if (row := listing.currentRow()) >= 0 and (key := rows[row][3]):
            host.enqueue([key])

    open_action = button("", open_selected, style="primary")
    enqueue = button(host.text("Add to queue"), queue_selected, style="flat")

    def selection(row):
        local = row >= 0 and rows[row][3] is not None
        open_action.setText(host.text("Play library match" if local else "Open in browser"))
        enqueue.setEnabled(local)

    listing.currentRowChanged.connect(selection)
    listing.itemActivated.connect(open_selected)
    listing.setCurrentRow(0)
    layout.addWidget(ActionGrid([open_action, enqueue, button(host.text("Close"), dialog.accept, style="flat")]))
    dialog.exec()
