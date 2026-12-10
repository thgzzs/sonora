"""Regenerate Stoctave's lockups, cover, PNG app icon and multi-size Windows ICO."""
from pathlib import Path
from struct import pack

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QImage, QPainter, QPen, QRadialGradient

from sonora.brand import paint_app_icon, paint_mark

ROOT = Path(__file__).resolve().parents[1]


def image(width, height):
    canvas = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.GlobalColor.transparent)
    return canvas


def png(icon):
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not icon.save(buffer, "PNG"):
        raise OSError("Could not encode the Stoctave icon.")
    return bytes(buffer.data())


def app_icons():
    sizes = (16, 24, 32, 48, 64, 128, 256)
    output = pack("<HHH", 0, 1, len(sizes))
    data = bytearray()
    for size in sizes:
        canvas = image(size, size)
        painter = QPainter(canvas)
        paint_app_icon(painter, size)
        painter.end()
        encoded = png(canvas)
        offset = 6 + 16 * len(sizes) + len(data)
        output += pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(encoded), offset)
        data.extend(encoded)
    (ROOT / "src/sonora/sonora.png").write_bytes(encoded)
    (ROOT / "packaging/sonora.ico").write_bytes(output + data)


def lockup(variant, color):
    canvas = image(810, 184)
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    paint_mark(painter, QRectF(20, 24, 134, 134), QColor(color))
    font = QFont("Geist")
    font.setPixelSize(98)
    font.setWeight(QFont.Weight.DemiBold)
    painter.setFont(font)
    painter.setPen(QColor(color))
    painter.drawText(QRectF(172, 0, 600, 125), Qt.AlignmentFlag.AlignVCenter, "Stoctave")
    font.setPixelSize(30)
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 8)
    painter.setFont(font)
    painter.drawText(QRectF(181, 121, 560, 42), Qt.AlignmentFlag.AlignVCenter, "PLAYER")
    painter.end()
    (ROOT / "docs/brand" / f"stoctave-{variant}.png").write_bytes(png(canvas))


def cover():
    canvas = image(1200, 800)
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    halo = QRadialGradient(QPointF(565, 374), 720)
    halo.setColorAt(0, QColor("#352857"))
    halo.setColorAt(.56, QColor("#18182a"))
    halo.setColorAt(1, QColor("#0d0e16"))
    painter.fillRect(canvas.rect(), halo)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for radius in range(205, 710, 53):
        color = QColor("#bba5ff")
        color.setAlpha(max(7, 41 - (radius - 205) // 14))
        painter.setPen(QPen(color, 1))
        painter.drawEllipse(QPointF(600, 394), radius, radius)
    paint_mark(painter, QRectF(405, 199, 390, 390), QColor("#d7c7ff"))
    painter.end()
    if not canvas.save(str(ROOT / "docs/brand/stoctave-cover.webp"), "WEBP", 90):
        raise OSError("Could not encode the Stoctave cover.")


if __name__ == "__main__":
    app = QGuiApplication([])
    QFontDatabase.addApplicationFont(str(ROOT / "src/sonora/fonts/Geist.ttf"))
    (ROOT / "docs/brand").mkdir(exist_ok=True)
    app_icons()
    lockup("light", "#dacaff")
    lockup("dark", "#302051")
    cover()
