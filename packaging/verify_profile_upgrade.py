"""Open a profile from the published Windows runtime in the renamed package."""
import argparse
import tomllib
from importlib import import_module
from pathlib import Path
from unittest.mock import patch

def credential_identity(credentials, profile):
    with (patch.object(credentials.sys, "platform", "win32"),
          patch.object(credentials, "windows_password", side_effect=lambda key, *_: key)):
        return credentials.password_for(profile)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seed", "verify"))
    cli.add_argument("profile", type=Path)
    cli.add_argument("fixture", type=Path)
    args = cli.parse_args()
    with (Path(__file__).resolve().parents[1] / "pyproject.toml").open("rb") as project:
        version = tomllib.load(project)["project"]["version"]
    module = "sonora" if args.action == "seed" else "stoctave"
    playback = import_module(f"{module}.playback")
    library = import_module(f"{module}.library")
    identity = import_module(f"{module}.identity")
    listenbrainz = import_module(f"{module}.listenbrainz")
    credentials = import_module(f"{module}.server_credentials")
    updates = import_module(f"{module}.updates")
    from PySide6.QtCore import QCoreApplication, QStandardPaths

    app = QCoreApplication([])
    app.setApplicationName(identity.PROFILE_ID)
    app.setOrganizationName(identity.PROFILE_ID)
    default_path = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    location = args.profile / "profile-location.txt"
    db = library.Catalog(args.profile)
    expected = args.profile / "credential-id.txt"
    if args.action == "seed":
        assert updates.installed_version() == "0.7.0"
        location.write_text(default_path, encoding="utf-8")
        # The shipped updater must offer the release page instead of attempting the new ZIP format.
        import io
        import json
        from threading import Event

        asset = f"Stoctave-{version}-Windows-x64-portable.zip"
        release = {"tag_name": f"v{version}", "assets": [{"name": asset, "digest": "sha256:" + "a" * 64,
                   "browser_download_url": f"{updates.RELEASES}/download/v{version}/{asset}"}]}
        candidate, = updates.published_releases(Event(), lambda *_a, **_kw: io.BytesIO(json.dumps([release]).encode()))
        assert candidate.version == version and not candidate.asset and candidate.url.endswith(f"/tag/v{version}")
        fixture = args.fixture.resolve(strict=True)
        result = library.scan(db, [fixture], playback, lambda *_: None, lambda: False)
        assert result[:3] == (1, 0, 0), result
        local, = db.file_track_ids(str(fixture))
        db.rate(local, 5)
        db.mark_played(local)
        server = db.save_music_server(library.MusicServer("upgrade-fixture", "Music server", "https://example.invalid", "fixture"))
        remote, = db.server_tracks(server, [{"id": "fixture", "title": "Remote fixture", "artist": "Fixture Artist", "duration": 45}])
        playlist = db.write("INSERT INTO playlists(name) VALUES ('Upgrade fixture')")
        db.playlist_add(playlist, [local, remote.id, local])
        event = db.mark_played(remote.id)
        listenbrainz.queue_listen(db, "fixture-account", event, remote, 1_700_000_001)
        db.configure("preferences", {"volume": 33, "theme": "Light"})
        db.configure("session", {"current": local, "upcoming": [remote.id, local]})
        expected.write_text(credential_identity(credentials, server), encoding="utf-8")
        return
    assert updates.installed_version() == version
    assert default_path == location.read_text(encoding="utf-8")
    playlist, = db.query("SELECT id FROM playlists WHERE name='Upgrade fixture'")[0]
    first, remote, last = db.tracks(playlist=playlist, limit=-1)
    assert first.id == last.id and first.rating == 5 and remote.remote_id == "fixture"
    assert {track.id for _, track, *_ in db.history_events()} == {first.id, remote.id}
    for _ in range(2):
        db = library.Catalog(args.profile)
        assert db.query("SELECT started_at_ms FROM listenbrainz_pending") == [(1_700_000_001_000,)]
    assert db.setting("session")["upcoming"] == [remote.id, first.id]
    assert db.setting("preferences")["volume"] == 33
    assert credential_identity(credentials, db.music_servers()[0]) == expected.read_text(encoding="utf-8")
    print("Preserved the legacy library, queue, playlist order, settings, history, pending listen timestamp, and credential lookup identity.")


if __name__ == "__main__":
    main()
