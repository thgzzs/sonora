"""Draw the Stoctave mark for the interface and packaging assets."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QBrush


def paint_mark(painter, bounds, brush):
    painter.save()
    painter.translate(bounds.left(), bounds.top())
    painter.scale(bounds.width() / 100, bounds.height() / 100)
    frame = QPainterPath(QPointF(31, 6))
    for x, y in ((69, 6), (94, 31), (94, 69), (69, 94), (31, 94), (6, 69), (6, 31)):
        frame.lineTo(x, y)
    frame.closeSubpath()
    painter.setPen(QPen(QBrush(brush), 4.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(frame)
    painter.restore()
    dx, dy = bounds.width() * .135, bounds.height() * .135
    paint_ribbon(painter, bounds.adjusted(dx, dy, -dx, -dy), brush)


def paint_ribbon(painter, bounds, brush):
    painter.save()
    painter.translate(bounds.left(), bounds.top())
    painter.scale(bounds.width() / 100, bounds.height() / 100)
    path = QPainterPath(QPointF(78, 15))
    path.cubicTo(64, 13, 34, 24, 23, 35)
    path.cubicTo(12, 47, 20, 59, 35, 59)
    path.cubicTo(40, 59, 45, 55, 49, 51)
    path.cubicTo(37, 52, 28, 48, 33, 43)
    path.cubicTo(41, 37, 65, 29, 78, 29)
    path.cubicTo(91, 29, 90, 17, 78, 15)
    path.closeSubpath()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(brush)
    painter.drawPath(path)
    painter.translate(100, 100)
    painter.rotate(180)
    painter.drawPath(path)
    painter.restore()

    center = QPainterPath()
    center.moveTo(.50, .33)
    center.quadTo(.52, .48, .61, .50)
    center.quadTo(.52, .52, .50, .67)
    center.quadTo(.48, .52, .39, .50)
    center.quadTo(.48, .48, .50, .33)
    center.closeSubpath()
    painter.save()
    painter.translate(bounds.left(), bounds.top())
    painter.scale(bounds.width(), bounds.height())
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(brush)
    painter.drawPath(center)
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
