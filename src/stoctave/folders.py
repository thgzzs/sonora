"""Directory events feed the existing, serial library scanner."""
from pathlib import Path

from PySide6.QtCore import QFileSystemWatcher, QObject, QTimer, Signal, Slot


class MusicFolders(QObject):
    changed = Signal(object)
    retry = Signal(object)

    def __init__(self, parent, profile):
        super().__init__(parent)
        self.watcher = QFileSystemWatcher(self)
        self.watcher.directoryChanged.connect(self.schedule)
        self.profile = Path(profile).resolve()
        self.roots = set()
        self.failed = set()
        self.fallback = QTimer(self, interval=180_000)
        self.fallback.timeout.connect(self.recover)
        self.pending = set()
        self.debounce = QTimer(self, singleShot=True, interval=350)
        self.deadline = QTimer(self, singleShot=True, interval=1500)
        self.debounce.timeout.connect(self.flush)
        self.deadline.timeout.connect(self.flush)

    def contains(self, path):
        return any(path.is_relative_to(root) for root in self.roots)

    def set_roots(self, paths):
        self.roots = {Path(path) for path in paths}
        self.failed.intersection_update(self.roots)
        if self.roots:
            self.fallback.start()
        else:
            self.fallback.stop()
        self.pending = {path for path in self.pending if self.contains(path)}
        obsolete = [path for path in self.watcher.directories() if not self.contains(Path(path))]
        if obsolete:
            self.watcher.removePaths(obsolete)

    def recover(self):
        # A removed root loses its Qt watch. Retry those roots and any that
        # exceeded OS watch limits at the original polling cadence.
        missing = self.roots.difference(map(Path, self.watcher.directories()))
        retry = missing | self.failed
        self.failed.clear()
        if retry:
            self.retry.emit(sorted(retry))

    @Slot(object)
    def register(self, paths):
        # Qt must install watches on its owning thread before traversal continues.
        # SQLite creates and removes WAL files even during a read-only scan.
        paths = [str(path) for path in paths if self.contains(path) and path != self.profile]
        if paths:
            for name in self.watcher.addPaths(paths):
                self.failed.update(root for root in self.roots if Path(name).is_relative_to(root))

    def schedule(self, name):
        path = Path(name)
        if self.contains(path):
            self.pending.add(path)
            self.debounce.start()
            if not self.deadline.isActive():
                self.deadline.start()

    def flush(self):
        self.debounce.stop()
        self.deadline.stop()
        if self.pending:
            paths, self.pending = self.pending, set()
            self.changed.emit(paths)

    def stop(self):
        self.debounce.stop()
        self.deadline.stop()
        self.set_roots(())
