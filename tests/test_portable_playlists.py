from __future__ import annotations

import json
import tempfile
import unittest
import wave
from pathlib import Path

from stoctave import playback, portable
from stoctave.audius import PROFILE as AUDIUS
from stoctave.library import Catalog, MusicServer, scan

SERVER = MusicServer("original-server", "Home music", "https://music.example.test/rest-base", "private-username")
DIRECTORY = "9f6a442e-6372-49b0-9d45-892c57fa0602"


class PortablePlaylistTests(unittest.TestCase):
    def test_mixed_playlist_reopens_after_a_move_and_preserves_offline_references(self):
        with tempfile.TemporaryDirectory() as temporary:
            # The scanner canonicalizes paths. Windows can return a short-name temp directory.
            root = Path(temporary).resolve()
            source, other = Catalog(root / "old-profile"), Catalog(root / "fresh-profile")
            old = root / "old-folder"
            old.mkdir()
            media = old / "sample.wav"
            with wave.open(str(media), "wb") as fixture:
                fixture.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
                fixture.writeframes(b"\0\0" * 8000)
            scanned = scan(source, [media], playback, lambda *_: None, lambda: False)
            self.assertEqual(scanned[:3], (1, 0, 0), scanned)
            [local] = source.file_track_ids(str(media))
            source.save_music_server(SERVER)
            source.save_music_server(AUDIUS)
            remote, = source.server_tracks(SERVER, [{"id": "library/song", "title": "Remote"}])
            cloud, = source.server_tracks(AUDIUS, [{"id": "Abc1", "title": "Audius song"}])
            station = source.station("https://radio.example.test/live?temporary=secret", "Radio",
                                     saved=True, directory_id=DIRECTORY)
            original = source.write("INSERT INTO playlists(name) VALUES ('A mix')")
            source.playlist_add(original, [local, remote.id, local, station, cloud.id, remote.id])
            path = root / "mix.stoctave.json"
            self.assertTrue(portable.write_playlist(source, original, "A mix", path, lambda: False))
            exported = path.read_text()
            for secret in ("temporary=secret", "private-username", SERVER.url):
                self.assertNotIn(secret, exported)
            self.assertIn(DIRECTORY, exported)

            moved = root / "new-folder"
            old.rename(moved)
            document = portable.load_playlist(path)
            self.assertEqual(portable.media_to_scan(document, (), lambda: False), ([], (str(media),)))
            folders = [(portable.foreign_path(str(old)), moved)]
            files, unavailable = portable.media_to_scan(document, folders, lambda: False)
            self.assertEqual(unavailable, ())
            self.assertEqual(files, [str(moved / media.name)])
            rescanned = scan(other, files, playback, lambda *_: None, lambda: False)
            self.assertEqual(rescanned[:3], (1, 0, 0), rescanned)
            imported = portable.import_playlist(other, document, folders, {}, lambda: False)
            tracks = other.tracks(playlist=imported, limit=-1)
            self.assertEqual([track.id for track in tracks], [tracks[i].id for i in (0, 1, 0, 3, 4, 1)])
            self.assertEqual(Path(tracks[0].path), moved / media.name)
            self.assertEqual((tracks[1].title, tracks[1].remote_id, tracks[1].server_name),
                             ("Remote", "library/song", SERVER.name))
            self.assertIsNone(other.resolve_music_server(tracks[1].server_id))
            self.assertTrue(tracks[3].live)
            self.assertEqual(other.station_links(tracks[3].id)[0], DIRECTORY)
            self.assertEqual((tracks[4].server_id, tracks[4].remote_id), ("audius", "Abc1"))
            destination = other.save_music_server(MusicServer("new-server", "Home", SERVER.url, "other"))
            other.write("UPDATE portable_servers SET profile=? WHERE id=?", (destination.id, tracks[1].server_id))
            self.assertEqual(other.resolve_music_server(tracks[1].server_id), destination)
            self.assertEqual(other.playlist_items(imported)[-1][1], tracks[1].id)

    def test_invalid_and_canceled_import_preserve_catalog(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            db = Catalog(root / "profile")
            source = root / "data.stoctave.json"
            invalid = dict(format="stoctave-playlist", version=1, entries=[dict(source="local", path="../escape.wav")])
            source.write_text(json.dumps(invalid))
            with self.assertRaisesRegex(ValueError, "absolute paths"):
                portable.load_playlist(source)
            source.write_text(json.dumps(dict(invalid, entries=[dict(source="jamendo", id="12", title="Saved")])))
            playlist = portable.load_playlist(source)
            self.assertIsNone(portable.import_playlist(db, playlist, (), {}, lambda: True))
            self.assertEqual(db.query("SELECT id FROM playlists"), [])
            key = portable.import_playlist(db, playlist, (), {}, lambda: False)
            item, = db.tracks(playlist=key)
            self.assertEqual((item.server_id, item.remote_id, item.server_name), ("jamendo", "12", "Jamendo"))
