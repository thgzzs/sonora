"""Draw the Stoctave mark for the desktop and packaging assets."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QBrush


def paint_mark(painter, bounds, brush):
    painter.save()
    painter.translate(bounds.left(), bounds.top())
    painter.scale(bounds.width() / 100, bounds.height() / 100)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(QBrush(brush), 8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    rim = QPainterPath(QPointF(14, 59))
    for x, y in ((14, 35), (35, 14), (65, 14), (81, 30)):
        rim.lineTo(x, y)
    rim.moveTo(86, 41)
    for x, y in ((86, 65), (65, 86), (35, 86), (19, 70)):
        rim.lineTo(x, y)
    painter.drawPath(rim)
    for x, top, bottom in ((32, 48, 61), (44, 39, 66), (56, 34, 61), (68, 39, 52)):
        painter.drawLine(QPointF(x, top), QPointF(x, bottom))
    painter.restore()


def brand_pixmap(edge, ratio, color):
    size = round(edge * ratio)
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    paint_mark(painter, QRectF(0, 0, size, size), QBrush(QColor(color)))
    painter.end()
    pixmap.setDevicePixelRatio(ratio)
    return pixmap


def paint_app_icon(painter, edge, *, accent="#c1adff", surface="#392965", base="#101121", rim="#78649f"):
    painter.scale(edge / 100, edge / 100)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    background = QLinearGradient(4, 4, 96, 96)
    background.setColorAt(0, QColor(surface))
    background.setColorAt(1, QColor(base))
    painter.setBrush(background)
    painter.setPen(QPen(QColor(rim), 1.1))
    painter.drawRoundedRect(QRectF(3.5, 3.5, 93, 93), 21, 21)
    paint_mark(painter, QRectF(7, 7, 86, 86), QBrush(QColor(accent)))


def app_icon(colors):
    result = QIcon()
    for edge in (16, 24, 32, 48, 64):
        pixmap = QPixmap(edge, edge)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        paint_app_icon(painter, edge, accent=colors["accent"], surface=colors["canvas"],
                       base=colors["bg"], rim=colors["rim"])
        painter.end()
        result.addPixmap(pixmap)
    return result
