"""Preview and resolve portable playlists before writing to the active catalog."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFileDialog, QInputDialog, QListWidget, QListWidgetItem, QMessageBox

from . import playback, portable
from .library import scan
from .lookup import fetch
from .ui import ActionGrid, button, label, stack


def select_server(parent, host):
    profiles = host.db.music_servers()
    if not profiles:
        QMessageBox.information(parent, host.text("Link a music server"),
                                host.text("Connect a music server in Explore first. The imported tracks can be linked later."))
        return None
    titles = [f"{profile.name} · {profile.username} · {profile.url}" for profile in profiles]
    choice, accepted = QInputDialog.getItem(parent, host.text("Link a music server"), host.text("Saved music server"),
                                           titles, 0, False)
    return profiles[titles.index(choice)] if accepted else None


def export_portable(host, key, name):
    proposed = "".join("_" if char in '/\\:*?"<>|' else char for char in name).strip(". ")
    path, _ = QFileDialog.getSaveFileName(host, host.text("Export portable playlist"),
                                          (proposed or "playlist") + ".stoctave.json",
                                          host.text("Stoctave playlist (*.stoctave.json)"))
    if not path:
        return
    if not path.casefold().endswith(".stoctave.json"):
        path += ".stoctave.json"
    host.run_library_job(lambda stop, _: portable.write_playlist(host.db, key, name, path, stop),
                         "Exporting portable playlist…",
                         lambda saved: host.notify("Portable playlist exported." if saved else "Playlist export canceled."))


def open_portable(host, filename):
    def loaded(result):
        if result is not None:
            playlist, files, unavailable = result
            preview(host, playlist, files, unavailable)

    def read(stop, _):
        playlist = portable.load_playlist(filename)
        files, unavailable = portable.media_to_scan(playlist, (), stop)
        return None if stop() else (playlist, files, unavailable)

    host.run_library_job(read, "Inspecting portable playlist…", loaded)


def preview(host, playlist, files, unavailable):
    dialog = QDialog(host)
    dialog.setWindowTitle(host.text("Preview portable playlist"))
    dialog.resize(610, 426)
    content = stack(dialog, margins=18, spacing=10)
    title = label(playlist.name, "heading")
    title.setWordWrap(True)
    content.addWidget(title)
    summary = label("", "muted")
    summary.setWordWrap(True)
    content.addWidget(summary)
    listing = QListWidget()
    listing.setWordWrap(True)
    listing.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    content.addWidget(listing, 1)
    folders = {}
    links = {}
    profiles = {entry["server"]: entry["server_name"] for entry in playlist.entries if entry["source"] == "server"}
    gated = sum(entry["source"] == "jamendo" for entry in playlist.entries)
    stations = sum(entry["source"] == "radio" and not (entry["directory"] or entry["url"]) for entry in playlist.entries)
    configured = {profile.id for profile in host.db.music_servers()}
    aliases = {row[0] for row in host.db.query(
        "SELECT p.id FROM portable_servers p JOIN music_servers m ON m.id=p.profile WHERE m.id<>'audius'")}

    def unlinked_servers():
        return [key for key in profiles if links.get(key, key) not in configured and key not in aliases
                and portable.UNLINKED + key not in aliases]

    def mapping():
        return sorted(folders.items(), key=lambda pair: len(pair[0].parts), reverse=True)

    def show_items():
        listing.clear()
        summary.setText(host.text("{count} entries. Tracks with unavailable sources will stay in the playlist.").format(
            count=len(playlist.entries)))
        for path in unavailable[:80]:
            item = QListWidgetItem(host.text("Unavailable file · {path}").format(path=path))
            item.setData(Qt.ItemDataRole.UserRole, ("local", path))
            listing.addItem(item)
        if len(unavailable) > 80:
            listing.addItem(host.text("{count} additional unavailable paths").format(count=len(unavailable) - 80))
        unlinked = unlinked_servers()
        for key in unlinked[:80]:
            item = QListWidgetItem(host.text("Unlinked music server · {name}").format(name=profiles[key]))
            item.setData(Qt.ItemDataRole.UserRole, ("server", key))
            listing.addItem(item)
        if len(unlinked) > 80:
            listing.addItem(host.text("{count} additional unlinked servers").format(count=len(unlinked) - 80))
        if gated:
            listing.addItem(host.text("{count} Jamendo references will stay saved without playback.").format(count=gated))
        if stations:
            listing.addItem(host.text("{count} stations need a stream address.").format(count=stations))
        if not listing.count():
            listing.addItem(host.text("All local paths and music server profiles were found."))
        listing.setCurrentRow(0)

    def selected(kind):
        if (item := listing.currentItem()) is not None and (value := item.data(Qt.ItemDataRole.UserRole)) and value[0] == kind:
            return value[1]
        return None

    def map_folder():
        nonlocal files, unavailable
        path = selected("local") or next(iter(unavailable), "")
        start = str(portable.foreign_path(path).parent) if path else ""
        origin, accepted = QInputDialog.getText(dialog, host.text("Map a folder"),
                                                 host.text("Original folder in the playlist"), text=start)
        if not accepted:
            return
        try:
            origin = portable.foreign_path(origin.strip(), allow_root=True)
        except ValueError as error:
            QMessageBox.warning(dialog, host.text("Map a folder"), host.text(str(error)))
            return
        target = QFileDialog.getExistingDirectory(dialog, host.text("Choose the folder on this computer"))
        if not target:
            return
        folders[origin] = target
        result = fetch(host, host.text("Portable playlist"),
                       lambda canceled: portable.media_to_scan(playlist, mapping(), canceled.is_set),
                       message="Checking playlist paths…")
        if result is not None:
            files, unavailable = result
            show_items()

    def map_server():
        key = selected("server") or next(iter(unlinked_servers()), "")
        if key and (profile := select_server(dialog, host)):
            links[key] = profile.id
            show_items()

    content.addWidget(ActionGrid([button(host.text("Map folder…"), map_folder, style="flat"),
                                  button(host.text("Link server…"), map_server, style="flat")]))
    actions = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
    install = actions.addButton(host.text("Import playlist"), QDialogButtonBox.ButtonRole.AcceptRole)
    install.setEnabled(bool(playlist.entries))
    actions.accepted.connect(dialog.accept)
    actions.rejected.connect(dialog.reject)
    content.addWidget(actions)
    show_items()
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return

    def apply(stop, report):
        if files and not stop():
            scan(host.db, files, playback, lambda done, *_: report(done, len(files)), stop)
        return None if stop() else portable.import_playlist(host.db, playlist, mapping(), links, stop)

    def finish(key):
        if key is None:
            host.notify("Playlist import canceled.")
        else:
            host.navigate("Playlist", key)
            host.notify("Portable playlist imported.")

    host.run_library_job(apply, "Importing portable playlist…", finish)
