"""Opt-in, account-scoped listening history uploads."""
from __future__ import annotations

import json
import re
from contextlib import closing
from dataclasses import dataclass
from time import time
from urllib.error import HTTPError
from urllib.request import Request, build_opener
from uuid import UUID

from .identity import APP_AGENT, APP_NAME
from .navidrome import NoRedirect
from .online import LookupError, retry_delay, text_field

API = "https://api.listenbrainz.org/1"
CAPACITY = 500
MAX_FAILURES = 8


class Rejected(LookupError):
    def __init__(self, message, *, status=0, delay=0):
        super().__init__(message)
        self.status = status
        self.delay = delay


class ListenBrainz:
    def __init__(self, opener=None):
        self.open = opener or build_opener(NoRedirect()).open

    def request(self, path, token, canceled, body=None):
        if canceled.is_set():
            raise LookupError("ListenBrainz request canceled.")
        if token is not None and not re.fullmatch(r"[A-Za-z0-9_-]{8,160}", token):
            raise Rejected("Enter a valid ListenBrainz user token.", status=401)
        headers = {"User-Agent": APP_AGENT, "Accept": "application/json", "Content-Type": "application/json"}
        if token is not None:
            headers["Authorization"] = f"Token {token}"
        request = Request(API + path, data=body, headers=headers)
        try:
            with self.open(request, timeout=5) as response:
                payload = response.read(65_537)
        except HTTPError as error:
            with error:
                if error.code in (401, 403):
                    raise Rejected("ListenBrainz rejected the token. Connect again.", status=error.code) from None
                delay = retry_delay(error.headers.get("Retry-After"), "ListenBrainz") if error.code in (429, 503) else 0
                raise Rejected("ListenBrainz could not accept the listen.", status=error.code, delay=delay) from None
        except OSError:
            raise Rejected("ListenBrainz could not be reached. The listen is still pending.") from None
        try:
            if len(payload) > 65_536 or not isinstance(data := json.loads(payload), dict):
                raise ValueError
            return data
        except (ValueError, TypeError):
            raise Rejected("ListenBrainz returned an unreadable response.") from None

    def validate(self, token, canceled):
        data = self.request("/validate-token", token, canceled)
        account = text_field(data.get("user_name"), 200)
        if data.get("valid") is not True or not account:
            raise Rejected("ListenBrainz rejected the token.", status=401)
        return account

    def submit(self, token, entry, canceled):
        # The only transmitted fields are from this explicitly constructed payload.
        body = json.dumps({"listen_type": "single", "payload": [entry]}).encode()
        if self.request("/submit-listens", token, canceled, body).get("status") != "ok":
            raise Rejected("ListenBrainz did not acknowledge the listen.")


def metadata_text(value):
    value = text_field(value)
    if "://" in value or value.startswith(("/", "\\", "file:")) or re.match(r"^[A-Za-z]:[\\/]", value):
        return ""
    return value


def submission(track, recording, started):
    artist, title = metadata_text(track.artist), metadata_text(track.title)
    if not artist or not title:
        return None
    metadata = {"artist_name": artist, "track_name": title}
    if album := metadata_text(track.album):
        metadata["release_name"] = album
    extras = {"media_player": APP_NAME, "submission_client": APP_NAME}
    try:
        extras["recording_mbid"] = str(UUID(recording))
    except (TypeError, ValueError, AttributeError):
        pass
    metadata["additional_info"] = extras
    return {"listened_at": started, "track_metadata": metadata}


@dataclass
class ElapsedListen:
    previous: tuple[int, float] | None = None
    heard: int = 0
    started: int = 0
    queued: bool = False

    def advance(self, position, now, wall, duration):
        before, self.previous = self.previous, (position, now)
        if not before or self.queued or duration < 1000:
            return False
        moved, elapsed = position - before[0], round(1000 * (now - before[1]))
        if 0 < elapsed <= 1500 and 0 < moved <= elapsed + 120:
            self.heard += min(moved, elapsed)
            self.started = self.started or wall
        return self.heard >= min(240_000, duration // 2)


def queue_listen(catalog, account, event, track, started):
    with closing(catalog.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("""SELECT d.recording_id FROM listening_events e
            LEFT JOIN online_details d ON d.track=e.track WHERE e.id=? AND e.track=?""", (event, track.id)).fetchone()
        if not row or (payload := submission(track, row[0], started)) is None:
            return
        db.execute("INSERT OR IGNORE INTO listenbrainz_pending(event,account,payload) VALUES(?,?,?)",
                   (event, account, json.dumps(payload)))
        db.execute("""DELETE FROM listenbrainz_pending WHERE event IN (
            SELECT event FROM listenbrainz_pending ORDER BY event DESC LIMIT -1 OFFSET ?)""", (CAPACITY,))


def deliver(catalog, account, token, client, canceled, *, clock=lambda: int(time())):
    selection = catalog.query("""SELECT event,payload,attempts FROM listenbrainz_pending
        WHERE account=? AND attempts<? AND next_attempt<=? ORDER BY event LIMIT 1""", (account, MAX_FAILURES, clock()))
    if not selection or canceled.is_set():
        return ""
    event, payload, attempts = selection[0]
    try:
        client.submit(token, json.loads(payload), canceled)
    except Rejected as error:
        if error.status in (401, 403):
            return "credentials"
        attempts += 1
        if 300 <= error.status < 500 and error.status not in (408, 425, 429):
            attempts = MAX_FAILURES
        delay = max(error.delay, min(3600, 15 * (2 ** attempts)))
        # Apply a service cooldown across this account, not just the selected event.
        with closing(catalog.connect()) as db, db:
            db.execute("UPDATE listenbrainz_pending SET attempts=?,next_attempt=? WHERE event=? AND account=?",
                       (attempts, clock() + delay, event, account))
            if error.status in (429, 503):
                db.execute("UPDATE listenbrainz_pending SET next_attempt=max(next_attempt,?) WHERE account=?",
                           (clock() + delay, account))
        return "retry"
    else:
        catalog.write("DELETE FROM listenbrainz_pending WHERE event=? AND account=?", (event, account))
        return "sent"
