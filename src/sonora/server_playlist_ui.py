"""Review one-way playlist transfers before committing a new copy."""
from PySide6.QtWidgets import QInputDialog, QMessageBox

from . import server_playlists
from .lookup import choose, fetch
from .navidrome import remote_text
from .portable_ui import select_server
from .server_browser import server_session


def import_playlist(host, client):
    playlists = fetch(host, "Music server", lambda stop: server_playlists.listing(client, stop))
    if playlists is None:
        return
    selected = choose(host, "Choose a server playlist", [
        " · ".join(filter(None, (remote_text(item, "name"), remote_text(item, "owner")))) or item["id"]
        for item in playlists])
    if selected is None:
        return
    result = fetch(host, "Music server", lambda stop: server_playlists.playlist(client, playlists[selected]["id"], stop))
    if result is None:
        return
    name, songs = result
    summary = host.text("Import {count} track(s) to a new local playlist?").format(count=len(songs))
    preview = "\n".join(remote_text(row, "title", row["id"], size=150) for row in songs[:12])
    if QMessageBox.question(host, host.text("Import server playlist"), f"{summary}\n\n{name}\n{preview}") != QMessageBox.StandardButton.Yes:
        return

    def finished(local_id):
        if local_id is not None:
            host.navigate("Playlist", local_id)
            host.notify("Server playlist copied to the local library.")

    host.run_library_job(lambda stop, _: server_playlists.import_snapshot(host.db, client, name, songs, stop),
                         "Saving server playlist…", finished)


def export_playlist(host, playlist_id, name):
    profile = select_server(host, host)
    if profile is None or (client := server_session(host, profile)) is None:
        return

    def prepare(stop):
        server_playlists.check_support(client, stop, writing=True)
        return server_playlists.export_candidates(host.db, playlist_id, profile)

    result = fetch(host, "Music server", prepare)
    if result is None:
        return
    tracks, total = result
    if not tracks:
        host.notify("This playlist contains no tracks from the selected server.")
        return
    default, accepted = QInputDialog.getText(host, host.text("Copy playlist to music server"), host.text("New playlist name"), text=name)
    if not accepted or not (new_name := default.strip()[:150]):
        return
    summary = host.text("Create a playlist on {server} with {count} track(s)? {omitted} entries from other sources will be omitted.").format(
        server=profile.name, count=len(tracks), omitted=total - len(tracks))
    preview = "\n".join(track.title[:150] for track in tracks[:12])
    if QMessageBox.question(host, host.text("Copy playlist to music server"), f"{summary}\n\n{preview}") != QMessageBox.StandardButton.Yes:
        return
    ids = [track.remote_id for track in tracks]
    if fetch(host, "Music server", lambda stop: server_playlists.create_snapshot(client, new_name, ids, stop), timeout=29):
        host.notify("Playlist copied to the music server.")
