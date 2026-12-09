"""Wrapped, timed lyrics for the Song page and the Playing inspector."""
from __future__ import annotations

from collections import OrderedDict
from time import monotonic

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QPalette, QTextLayout, QTextOption
from PySide6.QtWidgets import QAbstractItemView, QListWidget, QListWidgetItem, QStyledItemDelegate

from .ui import WheelScroll, blend


class LyricDelegate(QStyledItemDelegate):
    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.layouts = OrderedDict()

    def text_layout(self, index, font):
        width = max(1, self.view.viewport().width() - 24)
        text = index.data(Qt.ItemDataRole.DisplayRole)
        key = text, font.key(), width
        if key not in self.layouts:
            layout = QTextLayout(text, font)
            options = QTextOption()
            options.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
            layout.setTextOption(options)
            layout.beginLayout()
            y = 0
            while (line := layout.createLine()).isValid():
                line.setLineWidth(width)
                line.setPosition(QPointF(0, y))
                y += line.height()
            layout.endLayout()
            self.layouts[key] = layout, round(y)
            if len(self.layouts) > 192:
                self.layouts.popitem(last=False)
        self.layouts.move_to_end(key)
        return self.layouts[key]

    def sizeHint(self, option, index):
        _, height = self.text_layout(index, option.font)
        return QSize(1, max(option.fontMetrics.height(), height) + 16)

    def paint(self, painter, option, index):
        text, _ = self.text_layout(index, option.font)
        intensity = self.view.intensity(index.row())
        palette = option.palette
        base = palette.color(QPalette.ColorRole.Base)
        accent = palette.color(QPalette.ColorRole.Highlight)
        painter.save()
        painter.setClipRect(option.rect)
        if intensity:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(blend(base, accent, .15 * intensity))
            painter.drawRoundedRect(QRectF(option.rect.adjusted(3, 1, -3, -1)), 7, 7)
        ink = palette.color(QPalette.ColorRole.Text)
        if self.view.active >= 0:
            ink = blend(palette.color(QPalette.ColorRole.PlaceholderText), ink, intensity)
        painter.setPen(ink)
        text.draw(painter, QPointF(option.rect.left() + 12, option.rect.top() + 8))
        painter.restore()


class LyricsView(QListWidget):
    def __init__(self, lines, motion_enabled):
        super().__init__()
        self.motion_enabled = motion_enabled
        self.active = -1
        self.previous = -1
        self.opacity = 1.
        self.follow_after = 0.
        self.following_scroll = False
        self.setObjectName("trackLyrics")
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.setWordWrap(True)
        self.setResizeMode(self.ResizeMode.Adjust)
        self.setItemDelegate(LyricDelegate(self))
        self.wheel = WheelScroll(self, motion_enabled)
        self.verticalScrollBar().sliderPressed.connect(self.hold_follow)
        self.fade = QVariantAnimation(self)
        self.fade.setDuration(190)
        self.fade.valueChanged.connect(self.fade_step)
        self.viewport().installEventFilter(self)
        for timestamp, text in lines:
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, timestamp)
            self.addItem(item)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.Wheel:
            self.hold_follow()
        return super().eventFilter(watched, event)

    def hold_follow(self):
        self.follow_after = monotonic() + 4
        if self.following_scroll:
            self.wheel.animation.stop()
            self.following_scroll = False

    def intensity(self, row):
        if row == self.active:
            return self.opacity
        if row == self.previous:
            return 1 - self.opacity
        return 0.

    def fade_step(self, value):
        self.opacity = value
        self.viewport().update()

    def set_active(self, row):
        if self.active == row:
            return
        self.fade.stop()
        self.previous, self.active = self.active, row
        animated = self.isVisible() and self.motion_enabled()
        if animated:
            self.fade.setStartValue(0.)
            self.fade.setEndValue(1.)
            self.fade.start()
        else:
            self.fade_step(1.)
        if row < 0 or monotonic() < self.follow_after:
            return
        rect = self.visualItemRect(self.item(row))
        center = self.viewport().height() // 2
        if not rect.isValid() or abs(rect.center().y() - center) < self.fontMetrics().height():
            return
        target = self.verticalScrollBar().value() + rect.center().y() - center
        if animated:
            self.following_scroll = True
            self.wheel.move_to(target, duration=240)
        else:
            self.verticalScrollBar().setValue(target)
