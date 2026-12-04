"""Shared native widgets, palette and artwork presentation."""
from __future__ import annotations

import hashlib
import re
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QAbstractTableModel, QEvent, QEasingCurve, QModelIndex, QPointF, QPropertyAnimation, QRectF, QSize, Qt, QVariantAnimation
from PySide6.QtGui import QBrush, QColor, QFont, QFontDatabase, QGuiApplication, QIcon, QImageReader, QLinearGradient, QRadialGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QAbstractItemView, QApplication, QFrame, QGraphicsOpacityEffect, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QPushButton, QSizePolicy, QSlider, QStyle, QStyleOptionButton, QStylePainter, QTableView, QToolTip, QVBoxLayout, QWidget

from .library import PAGE, clock

THEMES = {
    "Dark": dict(bg="#0d0e16", rail="#151725", panel="#1b1d2e", raised="#262941", hover="#353953",
                 line="#3f435e", text="#f7f7ff", dim="#bac1d7", accent="#c1adff", on_accent="#191127",
                 tint="#7859ee", canvas="#281e4b", rim="#c7bdff"),
    "Light": dict(bg="#f3f1fc", rail="#eae7f8", panel="#fcfbff", raised="#ebe7f7", hover="#e1daf6",
                  line="#cdc5e3", text="#221936", dim="#514864", accent="#5636ac", on_accent="#ffffff",
                  tint="#734bdb", canvas="#e4dbff", rim="#ffffff"),
    "OLED": dict(bg="#000000", rail="#0a0910", panel="#120f1b", raised="#211b30", hover="#2e2542",
                 line="#3b3250", text="#f6f3ff", dim="#c2b8d0", accent="#cdbaff", on_accent="#1a122a",
                 tint="#8969f3", canvas="#000000", rim="#b0a0d9"),
}


def _luminance(value):
    color = QColor(value)
    linear = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
              for c in (color.redF(), color.greenF(), color.blueF())]
    return sum(c * w for c, w in zip(linear, (.2126, .7152, .0722)))


def contrast(first, second):
    low, high = sorted((_luminance(first), _luminance(second)))
    return (high + .05) / (low + .05)


def theme_palette(theme, accent=""):
    colors = THEMES.get(theme, THEMES["Dark"]).copy()
    if QColor(accent).isValid():
        colors["tint"] = accent
        goal = "#000000" if theme == "Light" else "#ffffff"
        for step in range(21):
            candidate = blend(accent, goal, step / 20).name()
            if min(contrast(candidate, colors[surface]) for surface in ("bg", "panel", "raised", "hover")) >= 4.5:
                colors["accent"] = candidate
                break
    colors["on_accent"] = max(("#160e22", "#ffffff"), key=lambda ink: contrast(ink, colors["accent"]))
    return colors


@lru_cache(maxsize=1)
def register_fonts():
    """Load the packaged variable fonts through Qt, without requiring a system install."""
    loaded = set()
    fonts = Path(__file__).with_name("fonts")
    for name in ("Geist.ttf", "GeistMono.ttf"):
        font_id = QFontDatabase.addApplicationFont(str(fonts / name))
        if font_id >= 0:
            loaded.update(QFontDatabase.applicationFontFamilies(font_id))
    if "Geist" in loaded:
        font = QGuiApplication.font()
        font.setFamilies(["Geist", "Inter", "Segoe UI", "DejaVu Sans"])
        QGuiApplication.setFont(font)
    return frozenset(loaded)


def stylesheet(colors, density="Cozy", text_scale=100):
    c = colors
    scale = 9 if density == "Compact" else 11
    soft_line = blend(c["bg"], c["line"], .68).name()
    surface_edge = blend(c["line"], c["text"], .11).name()
    control_top = blend(c["raised"], c["accent"], .045).name()
    sheet = f"""
    QWidget {{ color:{c['text']}; font-family:'Geist','Inter','Segoe UI','DejaVu Sans'; font-size:13px; }}
    QMainWindow {{ background:{c['bg']}; }}
    QWidget#body, QWidget#content, QScrollArea {{ background:transparent; }}
    QFrame#tools {{ background:transparent; border-bottom:1px solid {soft_line}; }}
    QFrame#tabs {{ background:{c['rail']}; border:1px solid {soft_line}; border-radius:12px; }}
    QFrame#surface, QListWidget, QDialog {{ background:{c['panel']}; }}
    QFrame#rule {{ background:{c['line']}; max-height:1px; }}
    QLabel#muted, QLabel#caption {{ color:{c['dim']}; }}
    QLabel#caption {{ font-size:11px; font-weight:700; }}
    QLabel#accent {{ color:{c['accent']}; font-size:11px; font-weight:700; }}
    QLabel#wordmark {{ font-size:25px; font-weight:760; }}
    QLabel#heading {{ font-size:30px; font-weight:760; }}
    QLabel#featureTitle {{ font-size:22px; font-weight:740; }}
    QLabel#lyric {{ font-size:17px; font-weight:650; }}
    QLabel#section {{ font-size:19px; font-weight:710; }}
    QLabel#strong {{ font-weight:700; }}
    QLabel#mono {{ font-family:'Geist Mono','DejaVu Sans Mono','Menlo','Consolas'; font-size:11px; color:{c['dim']}; }}
    QPushButton {{ background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {control_top},stop:1 {c['raised']}); border:1px solid {surface_edge}; padding:{scale-4}px 12px; border-radius:10px; font-weight:620; }}
    QPushButton:hover {{ background:{c['hover']}; }}
    QPushButton:focus, QLineEdit:focus, QComboBox:focus, QListWidget:focus, QTableView:focus {{ border:1px solid {c['accent']}; }}
    QPushButton:disabled {{ color:{c['dim']}; }}
    QPushButton#primary {{ background:{c['accent']}; border:1px solid transparent; color:{c['on_accent']}; font-weight:730; }}
    QPushButton#primary:hover {{ border:1px solid {c['text']}; }}
    QPushButton#flat, QPushButton#nav, QPushButton#tab, QPushButton#icon, QPushButton#album {{ background:transparent; border:1px solid transparent; }}
    QPushButton#album {{ background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {control_top},stop:1 {c['panel']}); border:1px solid {soft_line}; border-top-color:{surface_edge}; border-radius:14px; }}
    QPushButton#trackLink {{ text-align:left; background:transparent; border:1px solid transparent; padding:0; }}
    QPushButton#trackLink:hover, QPushButton#trackLink:focus {{ color:{c['accent']}; border-bottom-color:{c['accent']}; }}
    QPushButton#flat, QPushButton#tab {{ color:{c['dim']}; }}
    QPushButton#nav {{ padding:{scale-3}px 10px; text-align:left; color:{c['dim']}; }}
    QPushButton#nav[chosen="true"], QPushButton#tab[chosen="true"], QPushButton#icon[chosen="true"] {{ background:{c['raised']}; color:{c['accent']}; border-color:{c['line']}; }}
    QPushButton#flat:hover, QPushButton#nav:hover, QPushButton#tab:hover, QPushButton#icon:hover, QPushButton#album:hover {{ background:{c['hover']}; color:{c['text']}; }}
    QPushButton#flat:focus, QPushButton#nav:focus, QPushButton#tab:focus, QPushButton#icon:focus, QPushButton#album:focus {{ border-color:{c['accent']}; }}
    QPushButton#icon {{ padding:0; }}
    QPushButton#icon[windowClose="true"]:hover {{ background:{'#f8cbd5' if c['bg'] == '#f3f1fc' else '#602940'}; }}
    QPushButton#round {{ background:qlineargradient(x1:0,y1:0,x2:.75,y2:1,stop:0 {blend(c['accent'], '#ffffff', .16).name()},stop:1 {c['accent']}); border:1px solid {blend(c['accent'], '#ffffff', .21).name()}; padding:0; border-radius:20px; }}
    QPushButton#round:hover, QPushButton#round:focus {{ border-color:{c['text']}; }}
    QPushButton#round:disabled {{ background:{c['raised']}; }}
    QLineEdit, QComboBox, QSpinBox, QPlainTextEdit {{ background:{c['raised']}; border:1px solid {surface_edge}; border-radius:9px; padding:7px 10px; selection-background-color:{c['accent']}; selection-color:{c['bg']}; }}
    QComboBox QAbstractItemView, QMenu {{ background:{c['panel']}; border:1px solid {c['line']}; padding:4px; selection-background-color:{c['hover']}; color:{c['text']}; }}
    QMenu::item {{ padding:6px 20px; }}
    QMenu::item:selected {{ background:{c['hover']}; }}
    QHeaderView::section {{ background:{c['bg']}; color:{c['dim']}; border:0; border-bottom:1px solid {c['line']}; padding:9px; font-size:11px; font-weight:700; }}
    QTableView {{ background:{c['bg']}; border:1px solid transparent; outline:0; gridline-color:transparent; selection-background-color:{c['raised']}; selection-color:{c['text']}; }}
    QTableView::item {{ padding-left:9px; padding-right:8px; border-bottom:1px solid {soft_line}; }}
    QTableView::item:hover {{ background:{c['hover']}; }}
    QListWidget {{ border:1px solid {soft_line}; border-radius:10px; outline:0; }}
    QListWidget::item {{ padding:8px; }}
    QListWidget#trackLyrics::item {{ padding:9px 12px; font-size:16px; font-weight:640; }}
    QListWidget::item:selected {{ background:{c['hover']}; }}
    QScrollArea {{ border:0; }} QScrollBar:vertical {{ background:transparent; width:8px; }}
    QScrollBar::handle:vertical {{ background:{c['line']}; border-radius:3px; min-height:32px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width:0; height:0; }}
    QSplitter::handle {{ background:transparent; }}
    QSlider::groove:horizontal {{ height:4px; border-radius:2px; background:{c['line']}; }}
    QSlider::sub-page:horizontal {{ background:{c['accent']}; border-radius:2px; }}
    QSlider::handle:horizontal {{ background:{c['accent']}; width:9px; border-radius:4px; margin:-3px 0; }}
    QSlider:focus {{ border:1px solid {c['accent']}; border-radius:4px; }}
    QSlider:disabled::handle {{ background:{c['line']}; }}
    QToolTip {{ background:{c['panel']}; color:{c['text']}; border:1px solid {c['line']}; padding:5px; }}
    """
    return re.sub(r"font-size:(\d+)px", lambda m: f"font-size:{round(int(m[1]) * text_scale / 100)}px", sheet) if text_scale != 100 else sheet


def blend(base, tint, strength):
    first, second = QColor(base), QColor(tint)
    return QColor(*(round(start + (end - start) * strength)
                    for start, end in zip(first.getRgb()[:3], second.getRgb()[:3])))


class Canvas(QWidget):
    """Quiet ambient color behind the main panels."""

    def __init__(self, colors):
        super().__init__()
        self.colors = colors

    def paintEvent(self, event):
        painter = QPainter(self)
        bounds = self.rect()
        base = QColor(self.colors["bg"])
        painter.fillRect(bounds, base)
        if self.colors["bg"] == "#000000":
            return
        radius = max(bounds.width() * .68, 1)
        wash = QRadialGradient(QPointF(bounds.width() * .45, -bounds.height() * .06), radius)
        wash.setColorAt(0, QColor(self.colors["canvas"]))
        wash.setColorAt(1, base)
        painter.fillRect(bounds, wash)


class Crossfade:
    """Fade a visual snapshot away while the incoming UI remains interactive."""

    def __init__(self, host):
        self.host = host
        self.cover = QLabel(host)
        self.cover.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.cover.hide()
        self.effect = QGraphicsOpacityEffect(self.cover)
        self.cover.setGraphicsEffect(self.effect)
        self.motion = QPropertyAnimation(self.effect, b"opacity", self.cover)
        self.motion.setDuration(175)
        self.motion.setStartValue(1.0)
        self.motion.setEndValue(0.0)
        self.motion.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self.motion.finished.connect(self.clear)

    def clear(self):
        self.motion.stop()
        self.cover.hide()
        self.cover.clear()

    def capture(self, enabled):
        self.clear()
        if enabled and self.host.isVisible():
            return self.host.grab()
        return None

    def show(self, snapshot):
        if snapshot is None or snapshot.isNull():
            return
        self.cover.setGeometry(self.host.rect())
        self.cover.setPixmap(snapshot)
        self.cover.raise_()
        self.effect.setOpacity(1.0)
        self.cover.show()
        self.motion.start()


class GlassPanel(QFrame):
    """Artwork-tinted depth and a soft highlight on custom desktop surfaces."""

    def __init__(self, colors, *, radius=17, bright=False, vertical=False, floating=False):
        super().__init__()
        self.colors = colors
        self.radius = radius
        self.bright = bright
        self.vertical = vertical
        self.floating = floating
        self.tint = QColor(colors["tint"])
        self.target_tint = self.tint
        self.tint_motion = None

    def set_tint(self, color, animate=False):
        color = QColor(color)
        if color == self.target_tint:
            return
        self.target_tint = color
        if self.tint_motion:
            self.tint_motion.stop()
        if not animate or not self.isVisible():
            self.apply_tint(color)
            return
        if not self.tint_motion:
            self.tint_motion = QVariantAnimation(self)
            self.tint_motion.setDuration(240)
            self.tint_motion.setEasingCurve(QEasingCurve.Type.OutCubic)
            self.tint_motion.valueChanged.connect(self.apply_tint)
        self.tint_motion.setStartValue(self.tint)
        self.tint_motion.setEndValue(color)
        self.tint_motion.start()

    def apply_tint(self, color):
        self.tint = color
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        inset = 4 if self.floating else .6
        box = QRectF(self.rect()).adjusted(inset, .7, -inset, -inset - .7)
        if box.isEmpty():
            return
        if self.floating:
            painter.setPen(Qt.PenStyle.NoPen)
            for spread, opacity in ((4, 16), (3, 22), (2, 32), (1, 45)):
                shadow = box.translated(0, 1.5).adjusted(-spread, -spread / 2, spread, spread / 2)
                painter.setBrush(QColor(0, 0, 0, opacity))
                painter.drawRoundedRect(shadow, self.radius + spread, self.radius + spread)
        edge = QPainterPath()
        edge.addRoundedRect(box, self.radius, self.radius)
        base = self.colors["panel"]
        end = box.bottomLeft() if self.vertical else box.bottomRight()
        surface = QLinearGradient(box.topLeft(), end)
        surface.setColorAt(0, blend(base, self.tint, .28 if self.bright else .17))
        surface.setColorAt(.54, blend(base, self.tint, .11))
        surface.setColorAt(1, blend(base, self.colors["bg"], .38))
        painter.fillPath(edge, surface)
        if self.colors["bg"] != "#000000":
            center = QPointF(box.left() + box.width() * .25, box.top() - box.height() * .06)
            light = QRadialGradient(center, max(box.width() * .65, box.height() * .55))
            highlight = QColor(255, 255, 255, 22 if self.bright else 13)
            light.setColorAt(0, highlight)
            highlight.setAlpha(0)
            light.setColorAt(1, highlight)
            painter.fillPath(edge, light)
        outline = QLinearGradient(box.topLeft(), box.bottomRight())
        outline.setColorAt(0, blend(self.colors["line"], self.colors["rim"], .51 if self.bright else .33))
        outline.setColorAt(.35, blend(self.colors["line"], self.tint, .24))
        outline.setColorAt(.66, QColor(self.colors["line"]))
        outline.setColorAt(1, blend(self.colors["line"], self.colors["bg"], .30))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QBrush(outline), 1))
        painter.drawPath(edge)
        inner = box.adjusted(1.2, 1.2, -1.2, -1.2)
        reflection = QLinearGradient(inner.topLeft(), inner.bottomLeft())
        reflection.setColorAt(0, QColor(255, 255, 255, 30 if self.bright else 15))
        reflection.setColorAt(.60, QColor(255, 255, 255, 0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QBrush(reflection), 1))
        painter.drawRoundedRect(inner, self.radius - 1, self.radius - 1)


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
    "minimize": [[(6,12),(18,12)]],
    "maximize": [[(6,6),(18,6),(18,18),(6,18),(6,6)]],
    "restore": [[(5,9),(15,9),(15,19),(5,19),(5,9)],[(9,9),(9,5),(19,5),(19,15),(15,15)]],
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


class ElidedLabel(QLabel):
    def __init__(self, value, style):
        super().__init__()
        self.full_text = value
        self.setObjectName(style)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setToolTip(value)
        self.setAccessibleName(value)

    def resizeEvent(self, event):
        self.setText(self.fontMetrics().elidedText(self.full_text, Qt.TextElideMode.ElideRight, self.width()))
        super().resizeEvent(event)


class NavButton(QPushButton):
    def paintEvent(self, event):
        painter = QStylePainter(self)
        options = QStyleOptionButton()
        self.initStyleOption(options)
        allowance = self.iconSize().width() + 6 if not self.icon().isNull() else 0
        options.text = self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight,
                                                    max(0, self.width() - allowance - 20))
        painter.drawControl(QStyle.ControlElement.CE_PushButton, options)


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
    button_type = NavButton if style in ("nav", "trackLink") else QPushButton
    widget = button_type(title if style not in ("icon", "round") else "")
    if style == "nav":
        widget.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        widget.setToolTip(title)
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


class ResizeGrip(QWidget):
    def __init__(self, parent, edges, cursor):
        super().__init__(parent)
        self.edges = edges
        self.setCursor(cursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.window().windowHandle().startSystemResize(self.edges):
            event.accept()
        else:
            super().mousePressEvent(event)


class WindowChrome(QWidget):
    """App-level window controls and native drag and resize targets."""

    def __init__(self, window, canvas):
        super().__init__(canvas)
        self.host = window
        self.drag_start = None
        row = stack(self, horizontal=True, margins=(0, 0, 6, 0), spacing=2)
        row.addStretch()
        self.minimize = window.control("Minimize window", "minimize", window.showMinimized, size=30)
        self.maximize = window.control("Maximize window", "maximize", self.toggle_maximize, size=30)
        self.close_button = window.control("Close window", "close", window.close, size=30)
        self.close_button.setProperty("windowClose", True)
        for item in (self.minimize, self.maximize, self.close_button):
            row.addWidget(item)

        edge = Qt.Edge
        cursor = Qt.CursorShape
        self.grips = [
            ResizeGrip(canvas, edges, shape) for edges, shape in (
                (edge.LeftEdge, cursor.SizeHorCursor), (edge.RightEdge, cursor.SizeHorCursor),
                (edge.TopEdge, cursor.SizeVerCursor), (edge.BottomEdge, cursor.SizeVerCursor),
                (edge.TopEdge | edge.LeftEdge, cursor.SizeFDiagCursor),
                (edge.TopEdge | edge.RightEdge, cursor.SizeBDiagCursor),
                (edge.BottomEdge | edge.LeftEdge, cursor.SizeBDiagCursor),
                (edge.BottomEdge | edge.RightEdge, cursor.SizeFDiagCursor),
            )
        ]
        canvas.installEventFilter(self)

    def toggle_maximize(self):
        if self.host.isMaximized():
            self.host.showNormal()
        else:
            self.host.showMaximized()

    def sync(self):
        fullscreen = self.host.isFullScreen()
        maximized = self.host.isMaximized()
        self.setVisible(not fullscreen)
        name = "Restore window" if maximized else "Maximize window"
        self.maximize.setIcon(icon("restore" if maximized else "maximize", self.host.colors()["text"]))
        self.maximize.setAccessibleName(name)
        self.maximize.setToolTip(name)
        for grip in self.grips:
            grip.setVisible(not (fullscreen or maximized))
        self.place_grips()

    def place_grips(self):
        width, height = self.parentWidget().size().toTuple()
        edge, corner = 6, 13
        areas = (
            (0, corner, edge, height - 2 * corner), (width - edge, corner, edge, height - 2 * corner),
            (corner, 0, width - 2 * corner, edge), (corner, height - edge, width - 2 * corner, edge),
            (0, 0, corner, corner), (width - corner, 0, corner, corner),
            (0, height - corner, corner, corner), (width - corner, height - corner, corner, corner),
        )
        for grip, area in zip(self.grips, areas):
            grip.setGeometry(*area)
            grip.raise_()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.Resize:
            self.place_grips()
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_start = event.globalPosition().toPoint()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag_start is not None and event.buttons() & Qt.MouseButton.LeftButton:
            offset = event.globalPosition().toPoint() - self.drag_start
            if offset.manhattanLength() >= QApplication.startDragDistance():
                self.drag_start = None
                self.host.windowHandle().startSystemMove()
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self.drag_start = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_start = None
            self.toggle_maximize()
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)


class Artwork:
    def __init__(self, directory):
        self.directory = directory
        self.cache = OrderedDict()

    def get(self, key, title, size, ratio=1.0):
        physical = max(1, round(size * ratio))
        token = key, title if not key else "", physical, ratio
        if token in self.cache:
            self.cache.move_to_end(token)
            return self.cache[token]
        pixmap = self._render(key, title, physical, ratio)
        pixmap.setDevicePixelRatio(ratio)
        if pixmap.width() ** 2 * 4 <= 8_388_608:
            self.cache[token] = pixmap
        while len(self.cache) > 128 or sum(item.width() ** 2 * 4 for item in self.cache.values()) > 25_165_824:
            self.cache.popitem(last=False)
        return pixmap

    def _render(self, key, title, size, ratio):
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        p = QPainter(pixmap)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, size, size), min(10 * ratio, size / 8), min(10 * ratio, size / 8))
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

    def tint(self, key, title=""):
        return self.get(key, title, 12).toImage().pixelColor(7, 5)

    def collage(self, tracks, size):
        unique = list(dict.fromkeys((track.artwork, track.album or track.title) for track in tracks))[:4]
        if len(unique) < 2:
            return self.widget(*(unique[0] if unique else ("", "")), size=size)
        image = QPixmap(size, size)
        image.fill(QColor("#171722"))
        painter = QPainter(image)
        painter.setClipRect(0, 0, size, size)
        gap = 3
        cell = (size - gap) // 2
        for i in range(4):
            artwork, title = unique[i % len(unique)]
            painter.drawPixmap((i % 2) * (cell + gap), (i // 2) * (cell + gap), self.get(artwork, title, cell))
        painter.end()
        picture = label()
        picture.setPixmap(image)
        picture.setFixedSize(size, size)
        return picture

    def widget(self, key="", title="", size=40):
        return CoverLabel(self, key, title, size)


class CoverLabel(QLabel):
    def __init__(self, artwork, key, title, size):
        super().__init__()
        self.artwork = artwork
        self.key = key
        self.title = title
        self.rendered = None
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(size, size)

    def set_cover(self, key, title):
        self.key, self.title = key, title
        self.refresh_cover()

    def set_square(self, size):
        self.setFixedSize(size, size)

    def refresh_cover(self):
        state = self.key, self.title, min(self.width(), self.height()), self.devicePixelRatioF()
        if state != self.rendered and state[2] > 0:
            self.rendered = state
            self.setPixmap(self.artwork.get(*state))

    def event(self, event):
        result = super().event(event)
        if hasattr(self, "rendered") and event.type() in (QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.DevicePixelRatioChange):
            self.refresh_cover()
        return result


class AlbumGrid(QWidget):
    def __init__(self, tiles, preferred):
        super().__init__()
        self.tiles = tiles
        self.preferred = preferred
        self.columns = 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(9)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        self.reflow(0)

    def minimumSizeHint(self):
        return QSize(0, self.grid.minimumSize().height())

    def reflow(self, width):
        gap = self.grid.spacing()
        columns = min(len(self.tiles), 12, max(1, (width + gap) // (self.preferred + gap)))
        if columns != self.columns:
            for tile, _ in self.tiles:
                self.grid.removeWidget(tile)
            for index in range(max(columns, self.columns)):
                self.grid.setColumnStretch(index, int(index < columns))
            for index, (tile, _) in enumerate(self.tiles):
                self.grid.addWidget(tile, index // columns, index % columns)
            self.columns = columns
        edge = max(48, min(192, (width - gap * (columns - 1)) // columns - 16))
        edge = edge // 8 * 8
        for tile, cover in self.tiles:
            cover.set_square(edge)
            tile.setMinimumHeight(edge + 24 + tile.fontMetrics().height() * 2)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow(event.size().width())


class TransportSlider(QSlider):
    """A Qt slider with exact pointer positioning and an optional track envelope."""

    def __init__(self, colors, *, timeline=False):
        super().__init__(Qt.Orientation.Horizontal)
        self.colors = colors
        self.timeline = timeline
        self.peaks = ()
        self.muted = False
        self.shape_key = None
        self.setMinimumWidth(56)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_peaks(self, peaks):
        if peaks != self.peaks:
            self.peaks = peaks
            self.shape_key = None
            self.update()

    def set_muted(self, muted):
        if muted != self.muted:
            self.muted = muted
            self.update()

    def track(self):
        return QRectF(7, 2, max(1, self.width() - 14), self.height() - 4)

    def position_at(self, x):
        track = self.track()
        offset = round(max(0, min(track.width(), x - track.left())))
        reverse = self.invertedAppearance() != self.isRightToLeft()
        return QStyle.sliderValueFromPosition(self.minimum(), self.maximum(), offset, round(track.width()), reverse)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self.setSliderDown(True)
            self.setSliderPosition(self.position_at(event.position().x()))
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.isSliderDown():
            self.setSliderPosition(self.position_at(event.position().x()))
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.isSliderDown() and event.button() == Qt.MouseButton.LeftButton:
            self.setSliderPosition(self.position_at(event.position().x()))
            self.setSliderDown(False)
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def event(self, event):
        if event.type() == QEvent.Type.UngrabMouse and self.isSliderDown():
            self.setSliderPosition(self.value())
            self.setSliderDown(False)
        if event.type() == QEvent.Type.ToolTip and self.timeline and self.maximum() > self.minimum():
            QToolTip.showText(event.globalPos(), clock(self.position_at(event.pos().x())), self)
            return True
        return super().event(event)

    def waveform_shape(self, track):
        reverse = self.invertedAppearance() != self.isRightToLeft()
        key = (track.width(), track.height(), reverse)
        if key != self.shape_key:
            path = QPainterPath()
            count = min(len(self.peaks), max(1, round(track.width() / 3)))
            step = track.width() / count
            width = min(2.4, step * .64)
            length = len(self.peaks)
            for i in range(count):
                start = i * length // count
                end = (i + 1) * length // count
                level = max(self.peaks[start:end])
                height = 2 + level * (track.height() - 4)
                x = track.left() + ((count - i - 1 if reverse else i) + .5) * step
                path.addRoundedRect(QRectF(x - width / 2, track.center().y() - height / 2, width, height), 1, 1)
            self.shape = path
            self.shape_key = key
        return self.shape

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        track = self.track()
        span = round(track.width())
        reverse = self.invertedAppearance() != self.isRightToLeft()
        position = QStyle.sliderPositionFromValue(self.minimum(), self.maximum(), self.sliderPosition(), span, reverse)
        x = track.left() + position
        y = track.center().y()
        inactive = QColor(self.colors["line"])
        active = QColor(self.colors["accent"])
        if self.muted:
            active = QColor(self.colors["dim"])
        painter.setPen(Qt.PenStyle.NoPen)
        if self.peaks:
            shape = self.waveform_shape(track)
            painter.fillPath(shape, blend(self.colors["dim"], self.colors["rail"], .34))
            if position != (span if reverse else 0):
                fill = QRectF(x if reverse else track.left(), 0, span - position if reverse else position, self.height())
                painter.setClipRect(fill)
                painter.fillPath(shape, active)
                painter.setClipping(False)
        else:
            height = 6 if self.timeline else 5
            painter.setBrush(inactive)
            painter.drawRoundedRect(QRectF(track.left(), y - height / 2, span, height), height / 2, height / 2)
            width = span - position if reverse else position
            if width > 0:
                painter.setBrush(active)
                painter.drawRoundedRect(QRectF(x if reverse else track.left(), y - height / 2, width, height),
                                        height / 2, height / 2)
        if self.isEnabled():
            painter.setBrush(active)
            painter.setPen(QPen(QColor(self.colors["rail"]), 1.5))
            painter.drawEllipse(QPointF(x, y), 4.8 if self.timeline else 4.4, 4.8 if self.timeline else 4.4)
        if self.hasFocus():
            painter.setPen(QPen(active, 1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 6, 6)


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
        self.pages = OrderedDict()
        if limit is not None:
            first = self.reader(0, limit)
            self.pages[0] = first
            self.total = len(first)
        else:
            self.total = self.reader(0, 0, count=True)

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else self.total

    def columnCount(self, parent=QModelIndex()):
        return len(self.columns)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.columns[section]
        return None

    def track_at(self, row):
        if not 0 <= row < self.total:
            return None
        page = row // PAGE
        if page not in self.pages:
            self.pages[page] = self.reader(page * PAGE, PAGE)
            if len(self.pages) > 6:
                self.pages.popitem(last=False)
        self.pages.move_to_end(page)
        tracks = self.pages[page]
        return tracks[row % PAGE] if row % PAGE < len(tracks) else None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        col = index.column()
        if role not in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ForegroundRole, Qt.ItemDataRole.ToolTipRole) and (
                col != 1 or role not in (Qt.ItemDataRole.DecorationRole, Qt.ItemDataRole.FontRole)):
            return None
        track = self.track_at(index.row())
        if track is None:
            return None
        if role == Qt.ItemDataRole.DisplayRole:
            match col:
                case 0:
                    return "▶" if track.id == self.active else str(index.row() + 1)
                case 1:
                    return track.title
                case 2:
                    return track.credit
                case 3:
                    return track.record
                case 4:
                    return clock(track.duration)
        if role == Qt.ItemDataRole.DecorationRole and col == 1:
            return self.artwork.get(track.artwork, track.album or track.title, 29)
        if role == Qt.ItemDataRole.ForegroundRole:
            return QColor(self.colors["accent"] if track.id == self.active and col <= 1 else self.colors["text"] if col == 1 else self.colors["dim"])
        if role == Qt.ItemDataRole.FontRole and col == 1:
            font = QFont()
            font.setWeight(QFont.Weight.DemiBold)
            return font
        if role == Qt.ItemDataRole.ToolTipRole:
            if track.missing:
                status = "File missing" if track.missing == 1 else "Location unavailable"
                return f"{status}\n{track.path}"
            return track.path
        return None

    def set_active(self, key):
        old = self.active
        self.active = key
        if old == key:
            return
        changed = [page * PAGE + i for page, tracks in self.pages.items()
                   for i, track in enumerate(tracks) if track.id in (old, key)]
        for row in changed:
            self.dataChanged.emit(self.index(row, 0), self.index(row, 1))


class TrackTable(QTableView):
    def resizeEvent(self, event):
        super().resizeEvent(event)
        width = self.viewport().width()
        self.setColumnHidden(3, width < 630)
        self.setColumnHidden(2, width < 340)
        self.horizontalHeader().resizeSection(2, round(width * (.23 if width >= 630 else .32)))
        self.horizontalHeader().resizeSection(3, round(width * .25))


def table(model, compact):
    widget = TrackTable()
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
    widget.verticalHeader().setDefaultSectionSize(max(38 if compact else 44, widget.fontMetrics().height() + 15))
    header = widget.horizontalHeader()
    header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
    for col in (2, 3):
        header.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
    for col, width in ((0, 42), (4, 62)):
        header.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
        header.resizeSection(col, width)
    return widget
