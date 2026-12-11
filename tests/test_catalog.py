from __future__ import annotations

import os
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from zipfile import ZipFile

from stoctave.backup import stage_archive
from stoctave.library import Catalog, clock, read_playlist
from stoctave.playback import PlayQueue


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Catalog(self.tmp.name)
        self.first = self.add("Afterhours", "Grace Hall", 1, 0)
        self.second = self.add("Passage", "Grace Hall", 2, 1)

    def add(self, title, artist, number, plays):
        path = str(Path(self.tmp.name) / "Music" / "Seasons" / f"track-{number}.flac")
        return self.db.write("""INSERT INTO tracks (path,mtime,size,title,artist,album,album_artist,genre,
            year,disc,number,duration,codec,rate,depth,channels,bitrate,artwork,added,plays)
            VALUES (?,1,1,?,?,'Seasons','Various Artists','Ambient','2024',1,?,12300,'FLAC',96000,24,2,0,'',1,?)""",
            (path, title, artist, number, plays))

    def test_restore_stages_and_relinks_before_replacing_live_catalog(self):
        root = Path(self.tmp.name)
        original = Path(self.db.track(self.first).path).resolve().parent
        original.mkdir(parents=True)
        song = original / "track-1.flac"
        song.write_bytes(b"x")
        self.db.write("UPDATE tracks SET path=?,mtime=? WHERE id=?", (str(song), song.stat().st_mtime_ns, self.first))
        self.db.write("UPDATE tracks SET path=? WHERE id=?", (str(original / "track-2.flac"), self.second))
        self.db.write("INSERT INTO roots(path) VALUES(?)", (str(original),))
        self.db.rate(self.first, 4)
        key = self.db.write("INSERT INTO playlists(name) VALUES('Backup')")
        self.db.playlist_add(key, [self.first, self.first])
        database = root / "snapshot.sqlite3"
        self.db.export(database)
        backup = root / "saved.zip"
        with ZipFile(backup, "w") as archive:
            archive.write(database, "library.sqlite3")
        moved = root.resolve() / "Moved"
        original.rename(moved)
        active = Catalog(root / "target")
        active.configure("preferences", {"theme": "Light"})
        stage = stage_archive(backup, active.directory, lambda: False)
        self.addCleanup(stage.directory.cleanup)
        self.assertEqual(stage.roots(), [(str(original), False)])
        self.assertEqual(stage.map_root(str(original), str(moved), lambda: False), (1, 1, False))
        self.assertEqual(active.setting("preferences", {}), {"theme": "Light"})
        self.assertTrue(stage.apply(active, lambda: False))
        self.assertEqual(active.track(self.first).path, str(moved / song.name))
        self.assertEqual(active.track(self.first).rating, 4)
        self.assertEqual(active.tracks(playlist=key, ids=True), [self.first, self.first])

    def test_damaged_backup_artwork_cannot_touch_current_catalog(self):
        root = Path(self.tmp.name)
        database = root / "snapshot.sqlite3"
        self.db.export(database)
        backup = root / "invalid.zip"
        with ZipFile(backup, "w") as archive:
            archive.write(database, "library.sqlite3")
            archive.writestr("artwork/" + "a" * 64, b"bad")
        with self.assertRaisesRegex(ValueError, "damaged artwork"):
            stage_archive(backup, self.db.directory, lambda: False)
        self.assertIsNotNone(self.db.track(self.first))

    def test_restore_maps_a_folder_from_another_platform(self):
        root = Path(self.tmp.name).resolve()
        moved = root / "Moved"
        moved.mkdir()
        song = moved / "track-1.flac"
        song.write_bytes(b"x")
        original, separator = ("/offline/music", "/") if os.name == "nt" else ("R:\\Music", "\\")
        self.db.write("UPDATE tracks SET path=?,mtime=? WHERE id=?",
                      (original + separator + song.name, song.stat().st_mtime_ns, self.first))
        self.db.write("INSERT INTO roots(path) VALUES(?)", (original,))
        database = root / "snapshot.sqlite3"
        self.db.export(database)
        backup = root / "foreign.zip"
        with ZipFile(backup, "w") as archive:
            archive.write(database, "library.sqlite3")
        stage = stage_archive(backup, root, lambda: False)
        self.addCleanup(stage.directory.cleanup)
        self.assertEqual(stage.roots(), [(original, False)])
        self.assertEqual(stage.map_root(original, moved, lambda: False), (1, 0, False))
        self.assertEqual(stage.catalog.track(self.first).path, str(song))

    def test_substring_search_update_and_grouping(self):
        self.assertEqual([t.id for t in self.db.tracks(search="fter Hall")], [self.first])
        self.assertEqual([t.id for t in self.db.tracks(search="title:ge")], [self.second])
        self.assertEqual(len(self.db.tracks(group=("folder", str(Path(self.tmp.name) / "Music" / "Seasons")))), 2)
        self.db.write("UPDATE tracks SET title='Changed' WHERE id=?", (self.first,))
        self.assertFalse(self.db.tracks(search="Afterhours"))
        self.assertEqual(self.db.tracks(search="hang")[0].id, self.first)
        self.assertEqual(self.db.albums(), [("Seasons", "Various Artists", "", 2)])
        self.assertFalse(self.db.tracks(search='" OR host*'))

    def test_ratings_history_and_scoped_search(self):
        self.db.rate(self.second, 4)
        self.db.write("UPDATE tracks SET artist='Grace Hall · Pat Chen',genre='Ambient · Jazz' WHERE id=?", (self.second,))
        self.assertEqual(self.db.tracks(search='artist:"Pat Chen" codec:FLAC rating:4+', ids=True), [self.second])
        self.assertEqual(self.db.tracks(search='year:2024 rating:4', count=True), 1)
        self.assertEqual(self.db.tracks(group=("genre", "Jazz"), ids=True), [self.second])
        self.assertIn(("Pat Chen", 1), self.db.groups("artist"))
        self.assertEqual(self.db.suggest_title("Passge"), "Passage")
        self.db.mark_played(self.second)
        self.db.mark_played(self.first)
        self.db.mark_played(self.second)
        self.assertEqual([track.id for track, _ in self.db.listening_history()], [self.second, self.first, self.second])

    def test_history_removal_preserves_other_plays_and_library_data(self):
        self.db.mark_played(self.first)
        self.db.mark_played(self.second)
        self.db.mark_played(self.first)
        self.db.rate(self.first, 5)
        playlist = self.db.write("INSERT INTO playlists(name) VALUES ('Saved')")
        self.db.playlist_add(playlist, [self.first, self.second])
        latest, other, earlier = self.db.history_events()
        self.db.remove_history_events([latest[0], latest[0]])
        self.assertEqual([event_id for event_id, _, _ in self.db.history_events()], [other[0], earlier[0]])
        remaining = self.db.track(self.first)
        self.assertEqual((remaining.plays, remaining.last_played, remaining.rating), (1, earlier[2], 5))
        self.db.clear_history()
        self.assertEqual(self.db.history_events(), [])
        self.assertEqual(self.db.track(self.first).plays, 0)
        self.assertEqual(self.db.track(self.first).rating, 5)
        self.assertEqual(self.db.tracks(playlist=playlist, ids=True), [self.first, self.second])

    def test_duplicate_scan_and_custom_artwork(self):
        for key in (self.first, self.second):
            path = Path(self.db.track(key).path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"same audio fixture")
            stat = path.stat()
            self.db.write("UPDATE tracks SET mtime=?,size=? WHERE id=?", (stat.st_mtime_ns, stat.st_size, key))
        self.assertEqual(self.db.find_duplicates(lambda: False), 2)
        self.assertEqual(set(self.db.tracks(view="Duplicates", ids=True)), {self.first, self.second})
        cover = self.db.cache_artwork(path)
        self.db.write("UPDATE tracks SET custom_artwork=? WHERE id=?", (cover, self.first))
        self.assertEqual(self.db.track(self.first).artwork, cover)
        path.unlink()
        self.assertEqual(self.db.verify_files(lambda: False), 1)
        self.assertTrue(self.db.track(self.second).missing)

    def test_opt_in_nearby_selection_preserves_exact_and_supports_path_scope(self):
        accented = self.add("São Serenade", "Beyoncé", 3, 0)
        exact = self.add("Sao", "Junior", 4, 0)
        self.assertEqual(self.db.tracks(search="Sao", ids=True), [exact])
        self.assertEqual(self.db.tracks(search='path:"track-3.flac"', ids=True), [accented])
        if self.db.fts:
            self.assertIn(accented, self.db.nearby_tracks("Sao"))
            self.assertIn(accented, self.db.nearby_tracks("Beyonce"))
            self.assertIn(self.second, self.db.nearby_tracks("Passge"))
            self.assertEqual(self.db.nearby_tracks('path:"track-3.flac"'), [])

    def test_committed_undo_survives_reopening_and_does_not_overwrite_later_additions(self):
        key = self.db.write("INSERT INTO playlists(name) VALUES('Order')")
        self.db.playlist_add(key, [self.first, self.second, self.first])
        a, b, c = (row[0] for row in self.db.playlist_items(key))
        self.assertFalse(self.db.playlist_reorder(key, [b, a], remove=[c], expected=[a, c, b]))
        self.assertTrue(self.db.playlist_reorder(key, [b, a], remove=[c], expected=[a, b, c]))
        reopened = Catalog(self.tmp.name)
        self.assertTrue(reopened.undo_playlist(key))
        rows = reopened.playlist_items(key)
        self.assertEqual([row[1] for row in rows], [self.first, self.second, self.first])
        self.assertEqual([row[0] for row in rows[:2]], [a, b])
        self.assertFalse(reopened.undo_playlist(key))
        third = rows[-1][0]
        self.assertTrue(reopened.playlist_reorder(key, [a, third], remove=[b]))
        reopened.playlist_add(key, [self.second])
        self.assertTrue(reopened.undo_playlist(key))
        self.assertEqual(reopened.tracks(playlist=key, ids=True), [self.first, self.first])
        self.assertTrue(Catalog(self.tmp.name).undo_playlist(key, redo=True))
        self.assertEqual(reopened.tracks(playlist=key, ids=True), [self.first, self.first, self.second])
        self.assertFalse(reopened.undo_playlist(key, redo=True))

    def test_playlist_duplicates_reorder_remove_and_smart(self):
        pid = self.db.write("INSERT INTO playlists(name) VALUES ('Collected')")
        self.db.playlist_add(pid, [self.first, self.second, self.first])
        self.assertEqual([t.id for t in self.db.tracks(playlist=pid)], [self.first, self.second, self.first])
        a, b, c = (row[0] for row in self.db.playlist_items(pid))
        self.db.playlist_reorder(pid, [b, a], remove=[c])
        self.assertEqual([t.id for t in self.db.tracks(playlist=pid)], [self.second, self.first])
        smart = self.db.write("INSERT INTO playlists(name,rules) VALUES(?,?)",
                              ("Played", '[["codec", "=", "FLAC"], ["plays", ">=", 1]]'))
        self.assertEqual([t.id for t in self.db.tracks(playlist=smart)], [self.second])
        self.db.mark_played(self.first)
        self.assertEqual([t.id for t in self.db.tracks(playlist=smart)], [self.first, self.second])

    def test_local_m3u_and_pls(self):
        root = Path(self.tmp.name)
        for name, content in [
            ("a.m3u8", "#EXTM3U\nsub/Audio #1.flac\nhttps://example.org/a.mp3\n"),
            ("b.pls", "[playlist]\nFile1=sub/Audio #1.flac\nNumberOfEntries=1\n"),
            ("c.m3u8", "#EXTM3U\n" + (root / "sub/Audio #1.flac").as_uri() + "\n"),
        ]:
            playlist = root / name
            playlist.write_text(content, encoding="utf-8")
            self.assertEqual(read_playlist(playlist), [str(root / "sub/Audio #1.flac")])

    def test_backup_and_setting(self):
        path = Path(self.tmp.name) / "copy" / "library.sqlite3"
        path.parent.mkdir()
        self.db.configure("session", {"offset": 1000})
        self.db.export(path)
        restored = Catalog(path.parent)
        self.assertEqual(restored.setting("session"), {"offset": 1000})
        self.assertEqual(restored.track(self.first).title, "Afterhours")

    def test_migrate_pre_roadmap_catalog_with_playlists_and_session(self):
        playlist = self.db.write("INSERT INTO playlists(name,folder) VALUES ('Saved','Albums')")
        self.db.playlist_add(playlist, [self.second, self.first, self.second])
        smart = self.db.write("INSERT INTO playlists(name,rules) VALUES (?,?)", ("Rated", '[["rating",">=",4]]'))
        self.db.rate(self.second, 5)
        self.db.mark_played(self.second)
        self.db.write("UPDATE tracks SET favorite=1,custom_artwork='cover-key' WHERE id=?", (self.second,))
        session = {"current": self.second, "previous": [], "upcoming": [self.first], "offset": 1234}
        self.db.configure("session", session)
        with closing(self.db.connect()) as connection, connection:
            connection.executescript("""DROP TABLE replaygain;
                DROP INDEX by_cue;
                DROP INDEX by_known_hash_size;
                DROP INDEX by_file_key;
                ALTER TABLE tracks DROP COLUMN segment_end;
                ALTER TABLE tracks DROP COLUMN segment_start;
                ALTER TABLE tracks DROP COLUMN cue_path;
                ALTER TABLE tracks DROP COLUMN source_path;
                ALTER TABLE tracks DROP COLUMN file_key;""")
        for _ in range(2):
            restored = Catalog(self.tmp.name)
            track = restored.tracks(search="Passage")[0]
            self.assertEqual((track.id, track.rating, track.favorite, track.artwork), (self.second, 5, 1, "cover-key"))
            self.assertEqual(restored.tracks(playlist=playlist, ids=True), [self.second, self.first, self.second])
            self.assertEqual(restored.tracks(playlist=smart, ids=True), [self.second])
            self.assertEqual([item.id for item, _ in restored.listening_history()], [self.second])
            self.assertEqual(restored.setting("session"), session)
            self.assertEqual(restored.query("PRAGMA integrity_check"), [("ok",)])
            self.assertFalse(restored.query("PRAGMA foreign_key_check"))


class QueueTests(unittest.TestCase):
    def test_history_repeat_and_state(self):
        queue = PlayQueue()
        queue.start([1, 2, 3], 1)
        self.assertEqual(queue.current, 2)
        self.assertEqual(queue.advance(), 3)
        self.assertIsNone(queue.advance())
        queue.repeat = 1
        self.assertEqual(queue.advance(), 1)
        queue.repeat = 2
        self.assertEqual(queue.advance(), 1)
        self.assertEqual(queue.advance(automatic=False), 2)
        restored = PlayQueue(queue.dump())
        self.assertEqual(restored.back(), 1)

    def test_clock(self):
        self.assertEqual(clock(-1), "0:00")
        self.assertEqual(clock(3698001), "1:01:38")

    def test_shuffle_repeat_and_manual_skip_after_restore(self):
        queue = PlayQueue()
        queue.start([1, 2, 3, 4])
        queue.shuffle(True)
        self.assertCountEqual(queue.upcoming, [2, 3, 4])
        queue.repeat = 2
        restored = PlayQueue(queue.dump())
        self.assertEqual(restored.upcoming, queue.upcoming)
        self.assertTrue(restored.shuffled)
        self.assertEqual(restored.advance(), 1)
        first = queue.upcoming[0]
        self.assertEqual(restored.advance(automatic=False), first)
        self.assertEqual(restored.advance(), first)
        restored.shuffle(False)
        self.assertEqual(restored.upcoming, sorted(set([2, 3, 4]) - {first}))


class RadioPlaylistTests(unittest.TestCase):
    def test_radio_occurrence_and_rating_survive_playlist_undo_and_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Catalog(directory)
            saved = db.station("https://station.example/live", "Groove Radio", saved=True)
            second = db.station("https://station.example/other", "Second Radio")
            db.rate(saved, 5)
            playlist = db.write("INSERT INTO playlists(name) VALUES ('Mixed')")
            db.playlist_add(playlist, [saved, second, saved])
            first, middle, duplicate = db.playlist_items(playlist)
            self.assertTrue(db.playlist_reorder(playlist, [middle[0], duplicate[0]], [first[0]]))
            self.assertTrue(db.undo_playlist(playlist))
            reopened = Catalog(directory)
            self.assertEqual(reopened.tracks(playlist=playlist, ids=True), [saved, second, saved])
            self.assertEqual(reopened.tracks(playlist=playlist, search="Groove rating:5", ids=True), [saved, saved])
            self.assertEqual(reopened.query("PRAGMA foreign_key_check"), [])
