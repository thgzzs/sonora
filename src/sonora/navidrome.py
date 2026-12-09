"""OpenSubsonic requests and stable music-server references."""
from __future__ import annotations

import hashlib
import json
import secrets
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .online import LookupError, APP_AGENT

SERVER_PAGE = 40


def server_url(value):
    try:
        parts = urlsplit(value.strip())
        port = parts.port
        if (parts.scheme not in ("http", "https") or not parts.hostname
                or parts.username is not None or parts.query or parts.fragment
                or any(ch.isspace() or ch == "\\" for ch in value.strip())
                or port == 0):
            raise ValueError
    except ValueError:
        raise LookupError("Enter a server address such as https://music.example.org.") from None
    return urlunsplit(parts._replace(path=parts.path.rstrip("/")))


def server_items(data, key):
    if isinstance(data, dict) and isinstance(items := data.get(key), list):
        return [item for item in items if isinstance(item, dict)
                and isinstance(key := item.get("id"), str) and 0 < len(key) <= 500]
    return []


def remote_text(data, key, default="", *, size=500):
    value = data.get(key)
    return value[:size] if isinstance(value, str) else default


def remote_number(data, key, maximum):
    value = data.get(key)
    return min(maximum, max(0, value)) if type(value) is int else 0


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        # A redirect cannot reuse the authenticated URL at a different endpoint.
        return None


class Subsonic:
    def __init__(self, profile, password, opener=None):
        self.profile = profile
        self.password = password
        self.opener = opener

    def url(self, endpoint, **fields):
        salt = secrets.token_hex(16)
        token = hashlib.md5((self.password + salt).encode(), usedforsecurity=False).hexdigest()
        params = dict(u=self.profile.username, t=token, s=salt, v="1.16.1", c="Sonora", f="json", **fields)
        address = server_url(self.profile.url)
        return f"{address}/rest/{endpoint}.view?{urlencode(params)}"

    def stream(self, key):
        return self.url("stream", id=key, format="raw")

    def request(self, endpoint, canceled, *, cover=False, **fields):
        limit = 1024 * 1024 if cover else 8 * 1024 * 1024
        if canceled.is_set():
            raise LookupError("Music server request canceled.")
        request = Request(self.url(endpoint, **fields), headers={"User-Agent": APP_AGENT})
        try:
            open_url = self.opener or build_opener(NoRedirect()).open
            with open_url(request, timeout=6) as response:
                data = bytearray()
                while not canceled.is_set():
                    block = response.read(min(65536, limit + 1 - len(data)))
                    if not block:
                        break
                    data.extend(block)
                    if len(data) > limit:
                        raise LookupError("The music server response is too large.")
        except HTTPError as error:
            status = error.code
            error.close()
            if status in (401, 403):
                raise LookupError("The music server rejected the sign-in.") from None
            if 300 <= status < 400:
                raise LookupError("Use the music server’s final address. The server redirected this request.") from None
            raise LookupError("The music server could not complete the request.") from None
        except LookupError:
            raise
        except (OSError, HTTPException, ValueError):
            raise LookupError("The music server could not be reached. Check its address and connection.") from None
        if canceled.is_set():
            raise LookupError("Music server request canceled.")
        if cover:
            return bytes(data)
        try:
            payload = json.loads(data)["subsonic-response"]
            status = payload.get("status")
            error_code = payload.get("error", {}).get("code")
        except (ValueError, TypeError, KeyError, AttributeError):
            raise LookupError("The address did not return a valid OpenSubsonic response.") from None
        if status == "ok":
            return payload
        if error_code in (40, 41, 42, 43, 44, 50):
            raise LookupError("The music server rejected the sign-in or access to this item.")
        if error_code == 70:
            raise LookupError("This item is no longer available on the music server.")
        raise LookupError("The music server could not complete the request.")

    def browse(self, canceled, category, offset=0, *, key="", query=""):
        count = SERVER_PAGE + 1
        if category == "Albums":
            page = self.request("getAlbumList2", canceled, type="alphabeticalByName", size=count, offset=offset)
            return server_items(page.get("albumList2"), "album")
        if category == "Search":
            page = self.request("search3", canceled, query=query, artistCount=0, albumCount=0,
                                songCount=count, songOffset=offset)
            return server_items(page.get("searchResult3"), "song")
        if category == "Artists":
            page = self.request("search3", canceled, query=query, artistCount=count, artistOffset=offset,
                                albumCount=0, songCount=0)
            return server_items(page.get("searchResult3"), "artist")
        if category == "Artist":
            page = self.request("getArtist", canceled, id=key)
            return server_items(page.get("artist"), "album")[offset:offset + count]
        page = self.request("getAlbum", canceled, id=key).get("album")
        return server_items(page, "song")[offset:offset + count]
