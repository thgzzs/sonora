"""Floating ten-band equalizer anchored to the playback dock."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QSignalBlocker, Qt
from PySide6.QtWidgets import QSlider, QWidget

from .ui import ChoiceBox, GlassPanel, label, stack


FREQUENCIES = ((29, "29"), (59, "59"), (119, "119"), (237, "237"), (474, "474"), (947, "947"),
               (1890, "1.9k"), (3770, "3.8k"), (7530, "7.5k"), (15000, "15k"))
PRESETS = {"Flat": (0,) * 10, "Warm": (3, 3, 2, 1, 0, 0, -1, -1, -2, -2),
           "Vocal presence": (-2, -2, -1, 0, 1, 2, 3, 2, 0, -1)}


class EqualizerPopup(QWidget):
    def __init__(self, host):
        super().__init__(host, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.host = host
        self.setAccessibleName(host.text("Equalizer"))
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        root = stack(self, margins=2)
        panel = GlassPanel(host.colors(), radius=19, vertical=True, floating=True, bright=True)
        root.addWidget(panel)
        content = stack(panel, margins=(12, 9, 12, 11), spacing=9)

        header = QWidget()
        row = stack(header, horizontal=True, spacing=7)
        row.addWidget(label(host.text("Equalizer"), "section"), 1)
        self.preset = ChoiceBox()
        self.preset.setAccessibleName(host.text("Preset"))
        for name in ("Custom", *PRESETS):
            self.preset.addItem(host.text(name), name)
        row.addWidget(self.preset)
        row.addWidget(host.control("Close equalizer", "close", self.close, size=28))
        content.addWidget(header)

        self.bands = []
        self.values = []
        bank = QWidget()
        row = stack(bank, horizontal=True, spacing=1)
        available = host.engine.supports("equalizer-10bands")
        for frequency, short in FREQUENCIES:
            column = QWidget()
            controls = stack(column, spacing=4)
            value = label("", "mono")
            value.setAlignment(Qt.AlignmentFlag.AlignCenter)
            controls.addWidget(value)
            slider = QSlider(Qt.Orientation.Vertical)
            slider.setObjectName("equalizerBand")
            slider.setAccessibleName(f"{frequency} Hz")
            slider.setRange(-12, 12)
            slider.setPageStep(3)
            slider.setEnabled(available)
            slider.valueChanged.connect(self.apply_sliders)
            controls.addWidget(slider, 1, Qt.AlignmentFlag.AlignHCenter)
            caption = label(short, "mono")
            caption.setToolTip(f"{frequency} Hz")
            caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
            controls.addWidget(caption)
            self.values.append(value)
            self.bands.append(slider)
            row.addWidget(column, 1)
        content.addWidget(bank, 1)
        self.preset.setEnabled(available)
        self.preset.currentIndexChanged.connect(self.apply_preset)
        if not available:
            message = label(host.text("The GStreamer equalizer plug-in is unavailable."), "muted")
            message.setWordWrap(True)
            content.addWidget(message)
        self.sync()

    def sync(self):
        bands = tuple(self.host.dsp["bands"])
        preset = next((name for name, levels in PRESETS.items() if levels == bands), "Custom")
        with QSignalBlocker(self.preset):
            self.preset.setCurrentIndex(self.preset.findData(preset))
        for slider, value, level in zip(self.bands, self.values, bands):
            if slider.value() != level:
                with QSignalBlocker(slider):
                    slider.setValue(level)
            reading = f"{level:+d}" if level else "0"
            if reading != value.text():
                value.setText(reading)
                slider.setToolTip(f"{slider.accessibleName()} · {reading} dB")

    def apply_sliders(self):
        self.host.apply_equalizer([slider.value() for slider in self.bands])
        self.sync()

    def apply_preset(self):
        if bands := PRESETS.get(self.preset.currentData()):
            self.host.apply_equalizer(list(bands))
            self.sync()

    def position_above_dock(self):
        anchor = self.host.equalizer_button
        dock = self.host.transport_panel
        screen = self.host.screen().availableGeometry()
        dock_top = dock.mapToGlobal(QPoint()).y()
        available_height = max(160, dock_top - screen.top() - 9)
        self.resize(min(screen.width() - 12, self.host.width() - 18, self.host.ui_size(570)),
                    min(available_height, max(202, self.host.ui_size(224))))
        center = anchor.mapToGlobal(anchor.rect().center())
        host_left = self.host.mapToGlobal(QPoint()).x()
        left = max(screen.left() + 4, host_left + 7)
        right = min(screen.right() - 4, host_left + self.host.width() - 7)
        x = min(max(left, center.x() - self.width() // 2), max(left, right - self.width()))
        y = max(screen.top() + 4, dock_top - self.height() - 5)
        self.move(x, y)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)
