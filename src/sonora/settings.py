"""Full-window settings using the same palette and controls as the player."""
from __future__ import annotations

import json
import re
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QKeySequence
from PySide6.QtWidgets import (
    QCheckBox, QColorDialog, QFileDialog, QFormLayout, QGridLayout, QLineEdit, QListWidget,
    QListWidgetItem, QScrollArea, QSlider, QSystemTrayIcon, QTabWidget, QWidget,
)

from .i18n import LANGUAGES
from .ui import ChoiceBox, GlassPanel, NumberField, PageFade, THEMES, button, label, stack, stylesheet, theme_palette, widget_palette

FREQUENCIES = ("29", "59", "119", "237", "474", "947", "1.89k", "3.77k", "7.53k", "15k")
PRESETS = {"Flat": [0] * 10, "Warm": [3, 3, 2, 1, 0, 0, -1, -1, -2, -2],
           "Vocal presence": [-2, -2, -1, 0, 1, 2, 3, 2, 0, -1]}
SWATCHES = {"Lavender": "#c1adff", "Sea glass": "#54cbb1", "Sky": "#68a9ed", "Amber": "#e5a448", "Rose": "#da7793", "Mint": "#81c67b"}


class EqualizerGrid(QWidget):
    def __init__(self, cells):
        super().__init__()
        self.cells = cells
        self.columns = 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(8)
        self.arrange(5)

    def arrange(self, columns):
        if columns == self.columns:
            return
        for cell in self.cells:
            self.grid.removeWidget(cell)
        for column in range(max(self.columns, columns)):
            self.grid.setColumnStretch(column, int(column < columns))
        for index, cell in enumerate(self.cells):
            self.grid.addWidget(cell, index // columns, index % columns)
        self.columns = columns

    def minimumSizeHint(self):
        return QSize(max(cell.minimumSizeHint().width() for cell in self.cells), self.grid.minimumSize().height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        gap = self.grid.spacing()
        width = max(cell.minimumSizeHint().width() for cell in self.cells)
        self.arrange(max(1, min(5, (event.size().width() + gap) // (width + gap))))


class SettingsPage(QWidget):
    def __init__(self, window, navigation):
        super().__init__(window)
        self.host = window
        self.t = window.text
        self.original = window.settings
        self.dsp = window.dsp
        self.accent = self.original.get("accent", "")
        self.outputs_loaded = False
        self.tab_fade = None
        self.surfaces = []
        self.setObjectName("settingsPage")
        root = stack(self, margins=(2, 0, 2, 2), spacing=0)
        panel = self.surface(window.colors(), 21, floating=True)
        root.addWidget(panel)
        self.panel_layout = stack(panel, margins=(23, 17, 23, 17), spacing=14)

        head = QWidget()
        row = stack(head, horizontal=True, spacing=12)
        row.addWidget(label(self.t("Settings"), "heading"), 1)
        row.addWidget(window.control("Back to player", "close", window.leave_preferences))
        self.panel_layout.addWidget(head)
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setUsesScrollButtons(True)
        self.tabs.tabBar().setExpanding(False)
        self.tabs.tabBar().setDrawBase(False)
        self.tabs.setAccessibleName(self.t("Settings"))
        self.panel_layout.addWidget(self.tabs, 1)

        self.build_appearance(navigation)
        self.build_audio()
        self.build_equalizer()
        self.build_desktop()
        self.build_shortcuts()
        self.tabs.currentChanged.connect(self.tab_changed)

        self.error = label("", "muted")
        self.error.setWordWrap(True)
        self.error.hide()
        self.panel_layout.addWidget(self.error)
        footer = QWidget()
        row = stack(footer, horizontal=True, spacing=9)
        row.addStretch()
        row.addWidget(button(self.t("Cancel"), window.leave_preferences, style="flat"))
        row.addWidget(button(self.t("Apply changes"), self.apply, style="primary"))
        self.panel_layout.addWidget(footer)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        short = event.size().height() < 450
        self.panel_layout.setContentsMargins(*(14, 7, 14, 7) if short else (23, 17, 23, 17))
        self.panel_layout.setSpacing(5 if short else 14)

    def surface(self, colors, radius, **options):
        panel = GlassPanel(colors, radius=radius, vertical=True, **options)
        self.surfaces.append(panel)
        return panel

    def tab(self, name):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        page = QWidget()
        page.setObjectName("settingsPage")
        layout = stack(page, margins=(1, 12, 1, 4))
        card = self.surface(self.host.colors(), 16)
        card.setMaximumWidth(840)
        centered = QWidget()
        row = stack(centered, horizontal=True)
        row.addStretch(1)
        row.addWidget(card, 14)
        row.addStretch(1)
        layout.addWidget(centered)
        layout.addStretch()
        content = stack(card, margins=(16, 14, 16, 15), spacing=12)
        scroll.setWidget(page)
        self.tabs.addTab(scroll, self.t(name))
        return content

    def form(self, layout):
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(11)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(form)
        return form

    def row(self, form, caption, field):
        if caption:
            title = label(self.t(caption), "strong")
            title.setWordWrap(True)
            title.setBuddy(field)
            if not field.accessibleName():
                field.setAccessibleName(self.t(caption))
            form.addRow(title, field)
        else:
            form.addRow(field)

    def combo(self, choices, selected):
        result = ChoiceBox()
        for caption, value in choices:
            result.addItem(self.t(caption), value)
        result.setCurrentIndex(max(0, result.findData(selected)))
        return result

    def spin(self, low, high, value, suffix="", step=1):
        result = NumberField()
        result.setRange(low, high)
        result.setSingleStep(step)
        result.setSuffix(suffix)
        result.setValue(value)
        return result

    def check(self, caption, selected):
        result = QCheckBox(self.t(caption))
        result.setChecked(selected)
        return result

    def build_appearance(self, navigation):
        form = self.form(self.tab("Appearance"))
        self.theme = self.combo(((name, name) for name in THEMES), self.original.get("theme", "Dark"))
        self.density = self.combo(((name, name) for name in ("Cozy", "Compact")), self.original.get("density", "Cozy"))
        self.scale = self.spin(85, 155, self.original.get("scale", 100), "%", 5)
        self.language = self.combo(((title, key) for key, title in LANGUAGES.items()), self.original.get("language", "en"))
        for caption, field in (("Theme", self.theme), ("Density", self.density), ("Interface text size", self.scale), ("Language", self.language)):
            self.row(form, caption, field)

        picker = QWidget()
        colors = stack(picker, spacing=7)
        samples = QWidget()
        row = stack(samples, horizontal=True, spacing=7)
        for title, shade in SWATCHES.items():
            swatch = button("", lambda checked=False, value=shade: self.choose_accent(value))
            swatch.setAccessibleName(self.t(title))
            swatch.setToolTip(self.t(title))
            swatch.setFixedSize(27, 27)
            swatch.setStyleSheet(f"QPushButton {{background:{shade}; border-radius:13px; padding:0;}}")
            row.addWidget(swatch)
        row.addStretch()
        colors.addWidget(samples)
        editor = QWidget()
        fields = stack(editor, horizontal=True, spacing=7)
        self.accent_button = button(self.accent or self.t("Custom color…"), self.pick_accent)
        self.accent_button.setAccessibleName(self.t("Custom color…"))
        fields.addWidget(self.accent_button)
        fields.addWidget(button(self.t("Theme default"), lambda: self.choose_accent(""), style="flat"))
        fields.addStretch()
        colors.addWidget(editor)
        self.row(form, "Accent", picker)
        for signal in (self.theme.currentIndexChanged, self.density.currentIndexChanged, self.scale.valueChanged):
            signal.connect(self.preview)

        self.navigation = QListWidget()
        self.navigation.setMaximumHeight(126)
        for page, _ in navigation[1:]:
            entry = QListWidgetItem(self.t(page))
            entry.setData(Qt.ItemDataRole.UserRole, page)
            entry.setFlags(entry.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            entry.setCheckState(Qt.CheckState.Unchecked if page in self.original.get("hidden_nav", []) else Qt.CheckState.Checked)
            self.navigation.addItem(entry)
        self.row(form, "Visible pages", self.navigation)
        controls = QWidget()
        buttons = stack(controls, horizontal=True, spacing=6)
        buttons.addWidget(button(self.t("Import preset"), self.load_preset, style="flat"))
        buttons.addWidget(button(self.t("Export preset"), self.save_preset, style="flat"))
        buttons.addStretch()
        self.row(form, "Appearance preset", controls)

    def choose_accent(self, accent):
        self.accent = accent
        self.accent_button.setText(accent or self.t("Custom color…"))
        self.preview()

    def pick_accent(self):
        color = QColorDialog.getColor(QColor(self.accent or self.host.colors()["accent"]), self,
                                      self.t("Accent color"), QColorDialog.ColorDialogOption.DontUseNativeDialog)
        if color.isValid():
            self.choose_accent(color.name())

    def preview(self):
        colors = theme_palette(self.theme.currentData(), self.accent)
        self.setPalette(widget_palette(colors))
        self.setStyleSheet(stylesheet(colors, self.density.currentData(), self.scale.value()))
        for panel in self.surfaces:
            panel.colors = colors
            panel.set_tint(colors["tint"])
            panel.update()

    def load_preset(self):
        path, _ = QFileDialog.getOpenFileName(self, self.t("Import appearance preset"), "", "Sonora (*.json)")
        if not path:
            return
        try:
            with Path(path).open("rb") as source:
                raw = source.read(8193)
            if len(raw) > 8192:
                raise ValueError("Appearance presets are limited to 8 KiB.")
            preset = json.loads(raw)
            if not isinstance(preset, dict) or preset.get("version") != 1:
                raise ValueError("Choose a version 1 Sonora appearance preset.")
            name, shade, scale = (preset.get(key) for key in ("theme", "accent", "scale"))
            if name not in THEMES or not isinstance(shade, str) or (shade and not re.fullmatch(r"#[0-9a-fA-F]{6}", shade)):
                raise ValueError("The preset theme or accent is invalid.")
            if type(scale) is not int or not 85 <= scale <= 155:
                raise ValueError("The preset text size must be between 85 and 155.")
            self.theme.setCurrentIndex(self.theme.findData(name))
            self.scale.setValue(scale)
            self.choose_accent(shade)
            self.show_error("")
        except (OSError, ValueError, TypeError) as error:
            self.show_error(str(error))

    def save_preset(self):
        path, _ = QFileDialog.getSaveFileName(self, self.t("Export appearance preset"), "sonora-appearance.json", "JSON (*.json)")
        if path:
            try:
                data = dict(version=1, theme=self.theme.currentData(), accent=self.accent, scale=self.scale.value())
                Path(path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
                self.show_error("")
            except OSError as error:
                self.show_error(str(error))

    def build_audio(self):
        form = self.form(self.tab("Audio"))
        self.audio_tab = self.tabs.widget(self.tabs.count() - 1)
        self.device = self.combo((("System default", ""),), "")
        selected = self.original.get("device", self.host.engine.device) or ""
        if selected:
            self.device.addItem(selected, selected)
            self.device.setCurrentIndex(1)
        self.row(form, "Device", self.device)
        self.buffer = self.spin(0, 15000, self.original.get("buffer_ms", 0), " ms", 250)
        self.buffer.setSpecialValueText(self.t("Automatic"))
        self.buffer.setToolTip(self.t("Source buffering. Audio-device latency is independent."))
        self.row(form, "Source buffering", self.buffer)
        self.gain = self.check("Normalize playback volume", self.dsp["replaygain"])
        self.gain.setEnabled(self.host.engine.supports("rgvolume"))
        self.album_gain = self.check("Prefer album gain", self.dsp["album_gain"])
        self.album_gain.setEnabled(self.gain.isChecked() and self.gain.isEnabled())
        self.gain.toggled.connect(self.album_gain.setEnabled)
        self.row(form, "ReplayGain", self.gain)
        self.row(form, "", self.album_gain)
        self.preamp = self.spin(-20, 12, self.dsp["preamp"], " dB")
        self.row(form, "Preamp", self.preamp)
        self.balance = QSlider(Qt.Orientation.Horizontal)
        self.balance.setRange(-100, 100)
        self.balance.setValue(round(100 * self.dsp["balance"]))
        self.balance.setEnabled(self.host.engine.supports("audiopanorama"))
        self.row(form, "Stereo balance", self.balance)
        self.analyzer = self.check("Show spectrum in Now Playing", self.dsp["spectrum"])
        self.analyzer.setEnabled(self.host.engine.supports("spectrum"))
        self.row(form, "", self.analyzer)
        bands = (("Minimal · 16 bands", 16), ("Classic · 32 bands", 32), ("Detailed · 64 bands", 64))
        self.spectrum_size = self.combo(bands, self.dsp["spectrum_bands"])
        self.spectrum_size.setEnabled(self.analyzer.isChecked() and self.analyzer.isEnabled())
        self.analyzer.toggled.connect(self.spectrum_size.setEnabled)
        self.row(form, "Spectrum preset", self.spectrum_size)

    def build_equalizer(self):
        content = self.tab("Equalizer")
        self.equalizer_tab = self.tabs.widget(self.tabs.count() - 1)
        available = self.host.engine.supports("equalizer-10bands")
        preset = self.combo(((name, name) for name in ("Custom", *PRESETS)), "Custom")
        preset.setEnabled(available)
        form = self.form(content)
        self.row(form, "Preset", preset)
        self.bands = []
        cells = []
        for index, frequency in enumerate(FREQUENCIES):
            cell = QWidget()
            inside = stack(cell, spacing=5)
            caption = label(f"{frequency} Hz", "mono")
            caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
            inside.addWidget(caption)
            level = self.spin(-12, 12, self.dsp["bands"][index])
            level.setAccessibleName(f"{frequency} Hz")
            level.setEnabled(available)
            inside.addWidget(level)
            self.bands.append(level)
            cells.append(cell)
        content.addWidget(EqualizerGrid(cells))

        def set_preset():
            for field, value in zip(self.bands, PRESETS.get(preset.currentData(), ())):
                field.setValue(value)

        preset.currentIndexChanged.connect(set_preset)
        if not available:
            content.addWidget(label(self.t("The GStreamer equalizer plug-in is unavailable."), "muted"))

    def build_desktop(self):
        content = self.tab("Desktop")
        tray_available = QSystemTrayIcon.isSystemTrayAvailable()
        self.always_on_top = self.check("Always on top", self.original.get("always_on_top", False))
        self.tray = self.check("Show notification-area controls", self.original.get("tray", False))
        self.close_to_tray = self.check("Keep playing when the window is closed", self.original.get("close_to_tray", False))
        self.reduce_motion = self.check("Reduce motion", self.original.get("reduce_motion", False))
        self.waveform = self.check("Show waveform in the playback timeline", self.original.get("waveform", True))
        for field in (self.always_on_top, self.tray, self.close_to_tray, self.reduce_motion, self.waveform):
            content.addWidget(field)
        self.tray.setEnabled(tray_available)
        self.close_to_tray.setEnabled(tray_available)
        content.addWidget(button(self.t("Library and backup"), self.host.library_settings, style="flat"))
        for name in ("Mini player", "Focus"):
            content.addWidget(button(self.t(name), lambda checked=False, mode=name: self.open_mode(mode), style="flat"))

    def open_mode(self, mode):
        self.host.leave_preferences()
        self.host.set_mode(mode)

    def build_shortcuts(self):
        form = self.form(self.tab("Shortcuts"))
        self.keys = {}
        for command, (_, default) in self.host.shortcut_map().items():
            self.keys[command] = QLineEdit(self.original.get("shortcuts", {}).get(command, default))
            self.row(form, command, self.keys[command])

    def tab_changed(self, index):
        if index < 0:
            return
        self.host.settings_tab = index
        if self.tab_fade:
            self.tab_fade.clear()
        self.tab_fade = PageFade(self.tabs.widget(index))
        self.tab_fade.show(self.host.motion_enabled() and not self.reduce_motion.isChecked())
        if index != 1 or self.outputs_loaded:
            return
        self.outputs_loaded = True
        selected = self.device.currentData()
        known = self.host.engine.devices()
        self.device.clear()
        self.device.addItem(self.t("System default"), "")
        for key, (name, _) in known.items():
            self.device.addItem(name, key)
        if selected and selected not in known:
            self.device.addItem(selected, selected)
        self.device.setCurrentIndex(max(0, self.device.findData(selected)))

    def show_error(self, message):
        self.error.setText(self.t(message))
        self.error.setVisible(bool(message))

    def apply(self):
        overrides = {key: field.text().strip() for key, field in self.keys.items()}
        sequences = [QKeySequence.fromString(value, QKeySequence.SequenceFormat.PortableText).toString()
                     for value in overrides.values() if value]
        if any(not value or "Unknown" in value for value in sequences) or len(sequences) != len(set(sequences)):
            self.show_error("Settings were unchanged because a keyboard shortcut is invalid or duplicated.")
            return
        dsp = dict(replaygain=self.gain.isChecked(), album_gain=self.album_gain.isChecked(),
                   bands=[field.value() for field in self.bands], preamp=self.preamp.value(),
                   balance=self.balance.value() / 100, spectrum=self.analyzer.isChecked(),
                   spectrum_bands=self.spectrum_size.currentData())
        hidden = [item.data(Qt.ItemDataRole.UserRole) for i in range(self.navigation.count())
                  if (item := self.navigation.item(i)).checkState() == Qt.CheckState.Unchecked]
        updates = dict(theme=self.theme.currentData(), density=self.density.currentData(), accent=self.accent,
                       scale=self.scale.value(), language=self.language.currentData(), hidden_nav=hidden,
                       always_on_top=self.always_on_top.isChecked(), tray=self.tray.isChecked(),
                       close_to_tray=self.close_to_tray.isChecked(), reduce_motion=self.reduce_motion.isChecked(),
                       waveform=self.waveform.isChecked(), buffer_ms=self.buffer.value(), shortcuts=overrides)
        if error := self.host.apply_preferences(updates, dsp, self.device.currentData()):
            self.show_error(error)
