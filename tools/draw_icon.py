"""Regenerate the Sonora lockups, PNG app icon and multi-size Windows ICO."""
from pathlib import Path
from struct import pack

from PySide6.QtCore import QBuffer, QIODevice, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QImage, QPainter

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
        raise OSError("Could not encode the Sonora icon.")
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
    canvas = image(620, 160)
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    paint_mark(painter, QRectF(19, 18, 126, 126), QColor(color))
    font = QFont("Geist")
    font.setPixelSize(112)
    font.setWeight(QFont.Weight.DemiBold)
    painter.setFont(font)
    painter.setPen(QColor(color))
    painter.drawText(QRectF(152, 0, 430, 149), Qt.AlignmentFlag.AlignVCenter, "sonora")
    painter.end()
    (ROOT / "docs/brand" / f"sonora-{variant}.png").write_bytes(png(canvas))


if __name__ == "__main__":
    app = QGuiApplication([])
    QFontDatabase.addApplicationFont(str(ROOT / "src/sonora/fonts/Geist.ttf"))
    (ROOT / "docs/brand").mkdir(exist_ok=True)
    app_icons()
    lockup("light", "#dacaff")
    lockup("dark", "#302051")
