"""Regenerate the original Sonora application icon in Qt."""
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen

app = QGuiApplication([])
image = QImage(256, 256, QImage.Format.Format_ARGB32_Premultiplied)
image.fill(Qt.GlobalColor.transparent)
p = QPainter(image)
p.setRenderHint(QPainter.RenderHint.Antialiasing)
p.setPen(Qt.PenStyle.NoPen)
p.setBrush(QColor("#1c1b2a"))
p.drawRoundedRect(QRectF(5, 5, 246, 246), 55, 55)
p.setPen(QPen(QColor("#c4b6ff"), 11, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
for x, high, low in ((62, 114, 142), (95, 81, 175), (128, 58, 198), (161, 90, 166), (194, 115, 141)):
    p.drawLine(QPointF(x, high), QPointF(x, low))
p.end()
image.save(str(Path(__file__).resolve().parents[1] / "src/sonora/sonora.png"))
