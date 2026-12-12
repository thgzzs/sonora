"""Opt-in, account-scoped listening history uploads."""
from __future__ import annotations

import json
import re
from contextlib import closing
from dataclasses import dataclass
from http.client import HTTPException
from socket import gaierror
from ssl import SSLCertVerificationError
from time import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener
from uuid import UUID

from .identity import APP_AGENT, APP_NAME
from .navidrome import NoRedirect
from .online import LookupError, retry_delay, text_field

API = "https://api.listenbrainz.org/1"
CAPACITY = 500
MAX_FAILURES = 8


class Rejected(LookupError):
    def __init__(self, message, *, status=0, delay=0, unconfirmed=False):
        super().__init__(message)
        self.status = status
        self.delay = delay
        self.unconfirmed = unconfirmed


class ListenBrainz:
    def __init__(self, opener=None):
        self.open = opener or build_opener(NoRedirect()).open

    def request(self, path, token, canceled, body=None):
        if canceled.is_set():
            raise Rejected("ListenBrainz request canceled.")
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
                unconfirmed = body is not None and (error.code == 408 or error.code >= 500 and error.code != 503)
                raise Rejected("ListenBrainz could not confirm the request.", status=error.code, delay=delay,
                               unconfirmed=unconfirmed) from None
        except (OSError, HTTPException) as error:
            reason = error.reason if isinstance(error, URLError) else error
            before_send = isinstance(reason, (gaierror, ConnectionRefusedError, SSLCertVerificationError))
            raise Rejected("ListenBrainz could not be reached.", unconfirmed=body is not None and not before_send) from None
        try:
            if len(payload) > 65_536 or not isinstance(data := json.loads(payload), dict):
                raise ValueError
            return data
        except (ValueError, TypeError):
            raise Rejected("ListenBrainz returned an unreadable response.", unconfirmed=body is not None) from None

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
            raise Rejected("ListenBrainz did not acknowledge the listen.", unconfirmed=True)


def metadata_text(value):
    value = text_field(value)
    if "://" in value or value.startswith(("/", "\\", "file:")) or re.match(r"^[A-Za-z]:[\\/]", value):
        return ""
    return value


def submission_metadata(track, recording):
    return listen_payload(track.artist, track.title, track.album, recording)


def listen_payload(artist, title, release, recording):
    artist, title = metadata_text(artist), metadata_text(title)
    if not artist or not title:
        return None
    metadata = {"artist_name": artist, "track_name": title}
    if album := metadata_text(release):
        metadata["release_name"] = album
    extras = {"media_player": APP_NAME, "submission_client": APP_NAME}
    try:
        extras["recording_mbid"] = str(UUID(recording))
    except (TypeError, ValueError, AttributeError):
        pass
    metadata["additional_info"] = extras
    return {"track_metadata": metadata}


@dataclass
class ElapsedListen:
    previous: tuple[int, float] | None = None
    heard: int = 0
    started_at_ms: int = 0
    queued: bool = False

    def advance(self, position, now, wall_ms, duration):
        before, self.previous = self.previous, (position, now)
        if self.queued or duration < 1000:
            self.previous = None
            return False
        if not before:
            return False
        moved, elapsed = position - before[0], round(1000 * (now - before[1]))
        if 0 < elapsed <= 1500 and 0 < moved <= elapsed + 120:
            self.heard += min(moved, elapsed)
            self.started_at_ms = self.started_at_ms or wall_ms - elapsed
        return self.heard >= min(240_000, duration // 2)


def queue_listen(catalog, account, event, track, started_at_ms):
    if started_at_ms < 1000 or track.live or track.duration < 1000:
        return
    with closing(catalog.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("""SELECT d.recording_id FROM listening_events e
            LEFT JOIN online_details d ON d.track=e.track WHERE e.id=? AND e.track=?""", (event, track.id)).fetchone()
        if not row or (payload := submission_metadata(track, row[0])) is None:
            return
        db.execute("""INSERT OR IGNORE INTO listenbrainz_pending(event,account,payload,started_at_ms)
                   VALUES(?,?,?,?)""", (event, account, json.dumps(payload), started_at_ms))
        db.execute("""DELETE FROM listenbrainz_pending WHERE event IN (
            SELECT event FROM listenbrainz_pending ORDER BY event DESC LIMIT -1 OFFSET ?)""", (CAPACITY,))


def deliver(catalog, account, token, client, canceled, *, clock=lambda: int(time())):
    selection = catalog.query("""SELECT event,payload,attempts,started_at_ms FROM listenbrainz_pending
        WHERE account=? AND delivery_unconfirmed=0 AND attempts<? AND next_attempt<=?
        ORDER BY event LIMIT 1""", (account, MAX_FAILURES, clock()))
    if not selection or canceled.is_set():
        return ""
    event, payload, attempts, started_at_ms = selection[0]
    identity = event, account, started_at_ms
    try:
        try:
            entry = json.loads(payload)
        except ValueError:
            entry = None
        if not isinstance(entry, dict):
            raise Rejected("The listen has an invalid saved payload.", status=400)
        seconds = started_at_ms // 1000 or entry.get("listened_at", 0)
        if type(seconds) is not int or not 0 < seconds <= 253402300799:
            raise Rejected("The listen has an invalid start time.", status=400)
        # Rebuild even legacy entries through the allowlist before a retry.
        metadata = entry.get("track_metadata")
        if not isinstance(metadata, dict):
            raise Rejected("The listen has invalid metadata.", status=400)
        extra = metadata.get("additional_info")
        recording = extra.get("recording_mbid") if isinstance(extra, dict) else None
        entry = listen_payload(metadata.get("artist_name"), metadata.get("track_name"),
                               metadata.get("release_name"), recording)
        if entry is None:
            raise Rejected("The listen has invalid metadata.", status=400)
        if canceled.is_set():
            return ""
        # Persist before sending. A crash or lost reply may leave an accepted submission.
        with closing(catalog.connect()) as db, db:
            claimed = db.execute("""UPDATE listenbrainz_pending SET delivery_unconfirmed=1,attempts=?
                WHERE event=? AND account=? AND started_at_ms=? AND delivery_unconfirmed=0 AND attempts=?
                AND next_attempt<=?""", (MAX_FAILURES, *identity, attempts, clock())).rowcount
        if not claimed:
            return ""
        client.submit(token, entry | {"listened_at": seconds}, canceled)
    except Rejected as error:
        if error.unconfirmed:
            return "unconfirmed"
        if error.status in (401, 403):
            catalog.write("""UPDATE listenbrainz_pending SET delivery_unconfirmed=0,attempts=?
                WHERE event=? AND account=? AND started_at_ms=?""", (attempts, *identity))
            return "credentials"
        attempts += 1
        if 300 <= error.status < 500 and error.status not in (408, 425, 429):
            attempts = MAX_FAILURES
        delay = max(error.delay, min(3600, 15 * (2 ** attempts)))
        # Apply a service cooldown across this account, not just the selected event.
        with closing(catalog.connect()) as db, db:
            db.execute("""UPDATE listenbrainz_pending SET delivery_unconfirmed=0,attempts=?,next_attempt=?
                WHERE event=? AND account=? AND started_at_ms=?""",
                       (attempts, clock() + delay, *identity))
            if error.status in (429, 503):
                db.execute("UPDATE listenbrainz_pending SET next_attempt=max(next_attempt,?) WHERE account=?",
                           (clock() + delay, account))
        return "retry"
    else:
        catalog.write("DELETE FROM listenbrainz_pending WHERE event=? AND account=? AND started_at_ms=?",
                      identity)
        return "sent"
