"""Shared native widgets, palette and artwork presentation."""
from __future__ import annotations

import hashlib
from collections import OrderedDict

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QImageReader, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QAbstractItemView, QFrame, QHBoxLayout, QHeaderView, QLabel, QPushButton, QSlider, QTableView, QVBoxLayout, QWidget

from .library import PAGE, clock

THEMES = {
    "Dark": dict(bg="#12141a", rail="#151820", panel="#191c25", raised="#222633", hover="#282e3b", line="#2c303c", text="#f3f3f6", dim="#a5abba", accent="#91e4d0"),
    "Light": dict(bg="#f5f5f7", rail="#eaeaf0", panel="#ffffff", raised="#f0f0f5", hover="#e0e2ea", line="#d8dbe5", text="#222633", dim="#51596c", accent="#12715b"),
    "OLED": dict(bg="#000000", rail="#0a0a0d", panel="#101014", raised="#19191f", hover="#24242b", line="#292930", text="#f3f3f6", dim="#acadb7", accent="#91e4d0"),
}


def stylesheet(colors, density="Cozy"):
    c = colors
    scale = 9 if density == "Compact" else 11
    return f"""
    QWidget {{ color:{c['text']}; font-family:'Inter','Segoe UI','DejaVu Sans'; font-size:13px; }}
    QMainWindow, QWidget#main, QWidget#body, QWidget#content, QScrollArea {{ background:{c['bg']}; }}
    QFrame#rail, QFrame#transport {{ background:{c['rail']}; }}
    QFrame#inspector {{ background:{c['panel']}; border-left:1px solid {c['line']}; }}
    QFrame#transport {{ border-top:1px solid {c['line']}; }}
    QFrame#tools {{ background:{c['bg']}; border-bottom:1px solid {c['line']}; }}
    QFrame#surface, QListWidget, QDialog {{ background:{c['panel']}; }}
    QFrame#rule {{ background:{c['line']}; max-height:1px; }}
    QLabel#muted, QLabel#caption {{ color:{c['dim']}; }}
    QLabel#caption {{ font-size:11px; font-weight:700; }}
    QLabel#accent {{ color:{c['accent']}; font-size:11px; font-weight:700; }}
    QLabel#wordmark {{ font-size:25px; font-weight:760; }}
    QLabel#heading {{ font-size:31px; font-weight:740; }}
    QLabel#section {{ font-size:19px; font-weight:710; }}
    QLabel#strong {{ font-weight:700; }}
    QLabel#mono {{ font-family:'DejaVu Sans Mono','Menlo','Consolas'; font-size:11px; color:{c['dim']}; }}
    QPushButton {{ background:{c['raised']}; border:1px solid {c['line']}; padding:{scale-4}px 12px; border-radius:6px; font-weight:620; }}
    QPushButton:hover {{ background:{c['hover']}; }}
    QPushButton:focus, QLineEdit:focus, QComboBox:focus, QListWidget:focus, QTableView:focus {{ border:1px solid {c['accent']}; }}
    QPushButton:disabled {{ color:{c['dim']}; }}
    QPushButton#primary {{ background:{c['accent']}; border:1px solid transparent; color:{'#fff' if c['bg']=='#f5f5f7' else '#142422'}; font-weight:730; }}
    QPushButton#primary:hover {{ border:1px solid {c['text']}; }}
    QPushButton#flat, QPushButton#nav, QPushButton#tab, QPushButton#icon, QPushButton#album {{ background:transparent; border:1px solid transparent; }}
    QPushButton#flat, QPushButton#tab {{ color:{c['dim']}; }}
    QPushButton#nav {{ padding:{scale-3}px 10px; text-align:left; color:{c['dim']}; }}
    QPushButton#nav[chosen="true"], QPushButton#tab[chosen="true"], QPushButton#icon[chosen="true"] {{ background:{c['raised']}; color:{c['accent']}; }}
    QPushButton#flat:hover, QPushButton#nav:hover, QPushButton#tab:hover, QPushButton#icon:hover, QPushButton#album:hover {{ background:{c['hover']}; color:{c['text']}; }}
    QPushButton#flat:focus, QPushButton#nav:focus, QPushButton#tab:focus, QPushButton#icon:focus, QPushButton#album:focus {{ border-color:{c['accent']}; }}
    QPushButton#icon {{ padding:0; }}
    QPushButton#round {{ background:{c['accent']}; border:1px solid transparent; padding:0; border-radius:20px; }}
    QPushButton#round:hover, QPushButton#round:focus {{ border-color:{c['text']}; }}
    QPushButton#round:disabled {{ background:{c['raised']}; }}
    QLineEdit, QComboBox, QSpinBox, QPlainTextEdit {{ background:{c['raised']}; border:1px solid {c['line']}; border-radius:6px; padding:7px 10px; selection-background-color:{c['accent']}; selection-color:{c['bg']}; }}
    QComboBox QAbstractItemView, QMenu {{ background:{c['panel']}; border:1px solid {c['line']}; padding:4px; selection-background-color:{c['hover']}; color:{c['text']}; }}
    QMenu::item {{ padding:6px 20px; }}
    QMenu::item:selected {{ background:{c['hover']}; }}
    QHeaderView::section {{ background:{c['bg']}; color:{c['dim']}; border:0; border-bottom:1px solid {c['line']}; padding:9px; font-size:11px; font-weight:700; }}
    QTableView {{ background:{c['bg']}; border:1px solid transparent; outline:0; gridline-color:transparent; selection-background-color:{c['raised']}; selection-color:{c['text']}; }}
    QTableView::item {{ padding-left:9px; padding-right:8px; border-bottom:1px solid {c['line']}; }}
    QListWidget {{ border:1px solid {c['line']}; border-radius:6px; outline:0; }}
    QListWidget::item {{ padding:8px; }}
    QListWidget::item:selected {{ background:{c['hover']}; }}
    QScrollArea {{ border:0; }} QScrollBar:vertical {{ background:transparent; width:8px; }}
    QScrollBar::handle:vertical {{ background:{c['line']}; border-radius:3px; min-height:32px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width:0; height:0; }}
    QSplitter::handle {{ background:{c['line']}; }}
    QSlider::groove:horizontal {{ height:4px; border-radius:2px; background:{c['line']}; }}
    QSlider::sub-page:horizontal {{ background:{c['accent']}; border-radius:2px; }}
    QSlider::handle:horizontal {{ background:{c['accent']}; width:9px; border-radius:4px; margin:-3px 0; }}
    QSlider:focus {{ border:1px solid {c['accent']}; border-radius:4px; }}
    QSlider:disabled::handle {{ background:{c['line']}; }}
    QToolTip {{ background:{c['panel']}; color:{c['text']}; border:1px solid {c['line']}; padding:5px; }}
    """


# Normal, custom icons use the same 24-unit artwork grid.
LINES = {
    "home": [[(3,11),(12,4),(21,11)],[(5,10),(5,21),(10,21),(10,15),(14,15),(14,21),(19,21),(19,10)]],
    "music": [[(9,18),(9,6),(20,3),(20,15)],[(9,9),(20,6)]],
    "albums": [[(6,3),(20,3),(20,17)],[(3,6),(17,6),(17,21),(3,21),(3,6)]],
    "folder": [[(3,6),(9,6),(12,9),(21,9),(21,19),(3,19),(3,6)]],
    "genre": [[(4,4),(12,4),(21,13),(13,21),(4,12),(4,4)]],
    "queue": [[(4,5),(20,5)],[(4,10),(20,10)],[(4,15),(13,15)],[(15,15),(20,18),(15,21),(15,15)]],
    "lyrics": [[(5,4),(19,4),(19,17),(11,17),(7,21),(7,17),(5,17),(5,4)],[(8,8),(16,8)],[(8,12),(16,12)]],
    "plus": [[(12,5),(12,19)],[(5,12),(19,12)]],
    "close": [[(6,6),(18,18)],[(18,6),(6,18)]],
    "back": [[(15,5),(8,12),(15,19)]],
    "forward": [[(9,5),(16,12),(9,19)]],
    "leftpanel": [[(3,5),(21,5),(21,19),(3,19),(3,5)],[(9,5),(9,19)]],
    "rightpanel": [[(3,5),(21,5),(21,19),(3,19),(3,5)],[(15,5),(15,19)]],
    "full": [[(3,9),(3,3),(9,3)],[(15,3),(21,3),(21,9)],[(3,15),(3,21),(9,21)],[(15,21),(21,21),(21,15)]],
    "prev": [[(5,5),(5,19)]],
    "next": [[(19,5),(19,19)]],
    "pause": [[(9,6),(9,18)],[(15,6),(15,18)]],
    "shuffle": [[(3,6),(7,6),(16,18),(21,18)],[(17,14),(21,18),(17,22)],[(3,18),(7,18),(9,15)],[(14,9),(16,6),(21,6)],[(17,2),(21,6),(17,10)]],
    "repeat": [[(3,10),(3,6),(20,6)],[(17,3),(20,6),(17,9)],[(21,14),(21,18),(4,18)],[(7,15),(4,18),(7,21)]],
    "volume": [[(3,9),(7,9),(12,5),(12,19),(7,15),(3,15),(3,9)],[(15,9),(17,12),(15,15)],[(18,6),(21,12),(18,18)]],
    "mute": [[(3,9),(7,9),(12,5),(12,19),(7,15),(3,15),(3,9)],[(16,9),(21,15)],[(21,9),(16,15)]],
    "device": [[(3,5),(21,5),(21,16),(3,16),(3,5)],[(12,16),(12,20)],[(7,20),(17,20)]],
    "grid": [[(4,4),(10,4),(10,10),(4,10),(4,4)],[(14,4),(20,4),(20,10),(14,10),(14,4)],[(4,14),(10,14),(10,20),(4,20),(4,14)],[(14,14),(20,14),(20,20),(14,20),(14,14)]],
    "list": [[(4,6),(20,6)],[(4,12),(20,12)],[(4,18),(20,18)]],
    "settings": [[(4,6),(20,6)],[(4,12),(20,12)],[(4,18),(20,18)],[(8,3),(8,9)],[(15,9),(15,15)],[(10,15),(10,21)]],
    "search": [[(15,15),(20,20)]],
    "history": [[(12,7),(12,12),(16,15)],[(2,5),(2,10),(7,10)]],
    "brand": [[(3,10),(3,14)],[(7.5,6),(7.5,18)],[(12,3),(12,21)],[(16.5,7),(16.5,17)],[(21,10),(21,14)]],
    "up": [[(5,14),(12,7),(19,14)]],
    "down": [[(5,10),(12,17),(19,10)]],
    "more": [],
    "artist": [],
}


def icon(name, color, size=20):
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 12, size / 12)
    pen = QPen(QColor(color), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    for line in LINES.get(name, ()):
        p.drawPolyline(QPolygonF([QPointF(*point) for point in line]))
    if name in ("play", "prev", "next"):
        vertices = {"play": [(8,5),(19,12),(8,19)], "prev": [(17,6),(7,12),(17,18)], "next": [(7,6),(17,12),(7,18)]}
        p.setBrush(QColor(color))
        p.drawPolygon(QPolygonF([QPointF(*point) for point in vertices[name]]))
    if name == "search":
        p.drawEllipse(QRectF(3.5, 3.5, 13, 13))
    if name == "music":
        p.drawEllipse(QRectF(4, 16, 5, 4))
        p.drawEllipse(QRectF(15, 13, 5, 4))
    if name == "genre":
        p.drawPoint(QPointF(8, 8))
    if name == "heart":
        path = QPainterPath(QPointF(12, 20))
        path.cubicTo(10, 18, 3, 13, 3, 8)
        path.cubicTo(3, 4, 8, 2, 12, 7)
        path.cubicTo(16, 2, 21, 4, 21, 8)
        path.cubicTo(21, 13, 14, 18, 12, 20)
        p.drawPath(path)
    if name == "history":
        p.drawArc(QRectF(2, 3, 19, 18), 185 * 16, 335 * 16)
    if name == "artist":
        p.drawEllipse(QRectF(8, 3, 8, 8))
        p.drawArc(QRectF(4, 13, 16, 13), 0, 180 * 16)
    if name == "more":
        p.setBrush(QColor(color))
        for x in (5, 12, 19):
            p.drawEllipse(QPointF(x, 12), 1, 1)
    p.end()
    pixmap.setDevicePixelRatio(2)
    return QIcon(pixmap)


def label(value="", style=""):
    widget = QLabel(value)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    if style:
        widget.setObjectName(style)
    return widget


def rule():
    line = QFrame()
    line.setObjectName("rule")
    line.setFixedHeight(1)
    return line


def chosen(button, value):
    if button.property("chosen") != value:
        button.setProperty("chosen", value)
        button.style().unpolish(button)
        button.style().polish(button)


def button(title, action, *, style="", picture=None, color="#a5abba", size=32):
    widget = QPushButton(title if style not in ("icon", "round") else "")
    if style:
        widget.setObjectName(style)
    if picture:
        widget.setIcon(icon(picture, color))
        widget.setIconSize(QSize(17 if style == "nav" else 18, 17 if style == "nav" else 18))
    if style in ("icon", "round"):
        widget.setFixedSize(size, size)
        widget.setToolTip(title)
    widget.setAccessibleName(title)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.clicked.connect(action)
    return widget


def stack(parent=None, *, horizontal=False, margins=0, spacing=0):
    layout = QHBoxLayout(parent) if horizontal else QVBoxLayout(parent)
    if isinstance(margins, int):
        margins = (margins,) * 4
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return layout


class Artwork:
    def __init__(self, directory):
        self.directory = directory
        self.cache = OrderedDict()

    def get(self, key, title, size):
        token = key, title if not key else "", size
        if token in self.cache:
            self.cache.move_to_end(token)
            return self.cache[token]
        pixmap = self._render(key, title, size)
        self.cache[token] = pixmap
        if len(self.cache) > 64:
            self.cache.popitem(last=False)
        return pixmap

    def _render(self, key, title, size):
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        p = QPainter(pixmap)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, size, size), min(9, size / 8), min(9, size / 8))
        p.setClipPath(path)
        image = None
        if key:
            reader = QImageReader(str(self.directory / key))
            dimensions = reader.size()
            if dimensions.isValid():
                ratio = size / min(dimensions.width(), dimensions.height())
                if max(dimensions.width(), dimensions.height()) * ratio < size * 5:
                    reader.setScaledSize(QSize(max(1, round(dimensions.width() * ratio)), max(1, round(dimensions.height() * ratio))))
                    image = reader.read()
        if image is not None and not image.isNull():
            p.drawImage((size - image.width()) // 2, (size - image.height()) // 2, image)
        else:
            hue = (hashlib.blake2s(title.encode(), digest_size=1).digest()[0] * 359 // 255) if title else 218
            gradient = QLinearGradient(0, size, size, 0)
            gradient.setColorAt(0, QColor.fromHsv(hue, 64, 36))
            gradient.setColorAt(1, QColor.fromHsv(hue, 92, 82))
            p.fillRect(pixmap.rect(), gradient)
            p.setPen(QPen(QColor(235, 243, 255, 29), max(1, size / 240)))
            center = QPointF(size * .58, size * .46)
            for i in range(1, 11):
                radius = size * (.108 + .032 * i)
                p.drawEllipse(center, radius, radius)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(234, 242, 255, 130))
            p.drawEllipse(center, size * .03, size * .03)
        p.end()
        return pixmap

    def widget(self, key="", title="", size=40):
        result = label()
        result.setPixmap(self.get(key, title, size))
        result.setFixedSize(size, size)
        return result


class JumpSlider(QSlider):
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            ratio = max(0, min(1, (event.position().x() - 5) / max(1, self.width() - 10)))
            self.setValue(round(self.minimum() + (self.maximum() - self.minimum()) * ratio))
        super().mousePressEvent(event)


class Spectrum(QWidget):
    def __init__(self, accent, base):
        super().__init__()
        self.accent = QColor(accent)
        self.base = QColor(base)
        self.levels = ()

    def update_levels(self, values):
        self.levels = values
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(self.base)
        painter.drawLine(0, self.height() - 1, self.width(), self.height() - 1)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.accent)
        for index, value in enumerate(self.levels):
            step = self.width() / len(self.levels)
            height = max(1, (80 + max(-80, min(0, float(value)))) / 80 * (self.height() - 1))
            painter.drawRect(QRectF(index * step, self.height() - height, max(1, step - 2), height))
        painter.end()


class TrackModel(QAbstractTableModel):
    columns = ("#", "TITLE", "ARTIST", "ALBUM", "TIME")

    def __init__(self, reader, artwork, colored, *, limit=None, active=None):
        super().__init__()
        self.reader = reader
        self.artwork = artwork
        self.colors = colored
        self.limit = limit
        self.active = active
        self.rows = self.reader(0, limit or PAGE)
        self.more = limit is None and len(self.rows) == PAGE

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return len(self.columns)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.columns[section]
        return None

    def canFetchMore(self, parent=QModelIndex()):
        return not parent.isValid() and self.more

    def fetchMore(self, parent=QModelIndex()):
        if not self.canFetchMore(parent):
            return
        start = len(self.rows)
        batch = self.reader(start, PAGE)
        if batch:
            self.beginInsertRows(QModelIndex(), start, start + len(batch) - 1)
            self.rows.extend(batch)
            self.endInsertRows()
        self.more = len(batch) == PAGE

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        track = self.rows[index.row()]
        col = index.column()
        if role == Qt.ItemDataRole.DisplayRole:
            return ("▶" if track.id == self.active else str(index.row() + 1), track.title, track.credit, track.record, clock(track.duration))[col]
        if role == Qt.ItemDataRole.DecorationRole and col == 1:
            return self.artwork.get(track.artwork, track.album or track.title, 29)
        if role == Qt.ItemDataRole.ForegroundRole:
            return QColor(self.colors["accent"] if track.id == self.active and col <= 1 else self.colors["text"] if col == 1 else self.colors["dim"])
        if role == Qt.ItemDataRole.FontRole and col == 1:
            font = QFont()
            font.setWeight(QFont.Weight.DemiBold)
            return font
        if role == Qt.ItemDataRole.ToolTipRole:
            return track.path
        return None

    def set_active(self, key):
        old = self.active
        self.active = key
        for i, track in enumerate(self.rows):
            if track.id in (old, key):
                self.dataChanged.emit(self.index(i, 0), self.index(i, 1))


def table(model, compact):
    widget = QTableView()
    widget.setModel(model)
    widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    widget.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
    widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    widget.setShowGrid(False)
    widget.setWordWrap(False)
    widget.setTextElideMode(Qt.TextElideMode.ElideRight)
    widget.setIconSize(QSize(29, 29))
    widget.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    widget.verticalHeader().setVisible(False)
    widget.verticalHeader().setDefaultSectionSize(38 if compact else 44)
    header = widget.horizontalHeader()
    for col in (1, 2, 3):
        header.setSectionResizeMode(col, QHeaderView.ResizeMode.Stretch)
    for col, width in ((0, 42), (4, 62)):
        header.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
        header.resizeSection(col, width)
    return widget
