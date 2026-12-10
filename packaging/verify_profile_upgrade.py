"""Open a 0.6.1 fixture catalog with the release runtime on Windows."""
import argparse
from pathlib import Path
from unittest.mock import patch

from sonora import playback
from sonora.library import Catalog, MusicServer, scan
from sonora.server_credentials import password_for
from sonora.updates import installed_version


def credential_identity(profile):
    with (patch("sonora.server_credentials.sys.platform", "win32"),
          patch("sonora.server_credentials.windows_password", side_effect=lambda key, *_: key)):
        return password_for(profile)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seed", "verify"))
    cli.add_argument("profile", type=Path)
    cli.add_argument("fixture", type=Path)
    args = cli.parse_args()
    db = Catalog(args.profile)
    expected = args.profile / "credential-id.txt"
    if args.action == "seed":
        assert installed_version() == "0.6.1"
        fixture = args.fixture.resolve(strict=True)
        result = scan(db, [fixture], playback, lambda *_: None, lambda: False)
        assert result[:3] == (1, 0, 0), result
        local, = db.file_track_ids(str(fixture))
        db.rate(local, 5)
        db.mark_played(local)
        server = db.save_music_server(MusicServer("upgrade-fixture", "Music server", "https://example.invalid", "fixture"))
        remote, = db.server_tracks(server, [{"id": "fixture", "title": "Remote fixture"}])
        playlist = db.write("INSERT INTO playlists(name) VALUES ('Upgrade fixture')")
        db.playlist_add(playlist, [local, remote.id, local])
        db.configure("preferences", {"volume": 33, "theme": "Light"})
        db.configure("session", {"current": local, "upcoming": [remote.id, local]})
        expected.write_text(credential_identity(server), encoding="utf-8")
        return
    assert installed_version() == "0.7.0"
    playlist, = db.query("SELECT id FROM playlists WHERE name='Upgrade fixture'")[0]
    first, remote, last = db.tracks(playlist=playlist, limit=-1)
    assert first.id == last.id and first.rating == 5 and remote.remote_id == "fixture"
    assert db.history_events()[0][1].id == first.id
    assert db.setting("session")["upcoming"] == [remote.id, first.id]
    assert db.setting("preferences")["volume"] == 33
    assert credential_identity(db.music_servers()[0]) == expected.read_text(encoding="utf-8")
    print("Preserved the legacy library, queue, playlist order, settings, history, and credential lookup identity.")


if __name__ == "__main__":
    main()
