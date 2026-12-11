"""Listening history controls and the opt-in submission timer."""
from __future__ import annotations

import json
from sqlite3 import DatabaseError
from threading import Lock, Thread
from time import time_ns

from PySide6.QtCore import QObject, QTimer
from PySide6.QtWidgets import QDialog, QInputDialog, QLineEdit, QListWidget, QMessageBox

from .listenbrainz import ElapsedListen, ListenBrainz, MAX_FAILURES, deliver, queue_listen
from .lookup import InlineLookup, fetch
from .ui import ActionGrid, button, label, stack


class ListenSync(QObject):
    def __init__(self, host):
        super().__init__(host)
        self.host = host
        self.client = ListenBrainz()
        self.upload = InlineLookup(self)
        self.dispatch_lock = Lock()
        self.timer = QTimer(self, interval=15_000)
        self.timer.timeout.connect(self.flush)
        self.account = self.token = ""
        self.listen = ElapsedListen()
        self.event = None

    def start(self, account, token):
        self.stop()
        self.account, self.token = account, token
        self.reset_track()
        self.timer.start()
        self.flush()

    def stop(self):
        self.account = self.token = ""
        self.timer.stop()
        self.upload.cancel()

    def reset_track(self):
        self.listen = ElapsedListen()
        self.event = None

    def observe(self, track, position, now, playing):
        if not self.account or not playing:
            self.listen.previous = None
            return
        if not self.listen.queued and self.listen.advance(position, now, time_ns() // 1_000_000, track.duration) and self.event:
            self.listen.queued = True
            catalog, account, event, started_at_ms = self.host.db, self.account, self.event, self.listen.started_at_ms

            def store():
                try:
                    queue_listen(catalog, account, event, track, started_at_ms)
                except (OSError, DatabaseError):
                    # A local database failure cannot interrupt playback.
                    return

            Thread(target=store, name="Stoctave listen queue", daemon=True).start()

    def flush(self):
        if not self.token or self.upload.pending is not None:
            return
        account, token = self.account, self.token
        catalog = self.host.db

        def send(stop):
            if not self.dispatch_lock.acquire(blocking=False):
                return ""
            try:
                return deliver(catalog, account, token, self.client, stop)
            finally:
                self.dispatch_lock.release()

        def done(result, error):
            if result == "credentials":
                self.stop()
                self.host.notify("ListenBrainz sign-in expired. Reconnect from Listening history.")

        self.upload.start(send, done)

    def settings(self, parent):
        host = self.host
        dialog = QDialog(parent)
        dialog.setWindowTitle(host.text("ListenBrainz"))
        dialog.resize(590, 400)
        layout = stack(dialog, margins=16, spacing=9)
        layout.addWidget(label("ListenBrainz", "heading"))
        description = label(host.text(
            "Connect to share eligible listens from this session. Stoctave sends artist, track, album, start time and any "
            "confirmed MusicBrainz recording ID. The token stays in memory. Pending listens stay on this device for the "
            "same account. Deleting local history removes its queued listens. Already-sent or in-flight listens can be "
            "managed on ListenBrainz."), "muted")
        description.setWordWrap(True)
        layout.addWidget(description)
        status = label("", "muted")
        layout.addWidget(status)
        pending = QListWidget()
        pending.setAccessibleName(host.text("Pending ListenBrainz submissions"))
        layout.addWidget(pending, 1)

        def connect():
            token, accepted = QInputDialog.getText(dialog, "ListenBrainz", host.text("User token from ListenBrainz settings"),
                                                   QLineEdit.EchoMode.Password)
            if accepted and token.strip():
                value = token.strip()
                account = fetch(host, "ListenBrainz", lambda stop: self.client.validate(value, stop))
                if account:
                    self.start(account, value)
                    refresh()

        def disconnect():
            self.stop()
            refresh()

        def clear():
            question = host.text("Clear pending uploads for all accounts on this device? Local listening history stays in place.")
            if QMessageBox.question(dialog, "ListenBrainz", question) == QMessageBox.StandardButton.Yes:
                host.db.write("DELETE FROM listenbrainz_pending")
                refresh()

        def retry():
            if self.account:
                host.db.write("UPDATE listenbrainz_pending SET attempts=0 WHERE account=? AND attempts>=?",
                              (self.account, MAX_FAILURES))
                self.flush()
                refresh()

        def refresh():
            status.setText(host.text("Connected as {account}").format(account=self.account) if self.account
                           else host.text("Disconnected. No listens are sent."))
            pending.clear()
            for account, payload, attempts in host.db.query(
                    "SELECT account,payload,attempts FROM listenbrainz_pending ORDER BY event DESC"):
                metadata = json.loads(payload)["track_metadata"]
                state = host.text("Needs review" if attempts >= MAX_FAILURES else "Pending")
                pending.addItem(f"{metadata['track_name']} · {metadata['artist_name']} · {account} · {state}")
            pause.setEnabled(bool(self.account))
            retry_button.setEnabled(bool(self.account and pending.count()))

        pause = button(host.text("Disconnect"), disconnect, style="flat")
        retry_button = button(host.text("Retry failed uploads"), retry, style="flat")
        layout.addWidget(ActionGrid([button(host.text("Connect…"), connect), pause, retry_button,
                                      button(host.text("Clear pending uploads…"), clear, style="flat"),
                                      button(host.text("Close"), dialog.accept, style="flat")]))
        refresh()
        update = QTimer(dialog, interval=2500)
        update.timeout.connect(refresh)
        update.start()
        dialog.exec()
