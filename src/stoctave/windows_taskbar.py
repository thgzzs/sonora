"""Windows taskbar thumbnail buttons, independent of the system media session."""
from __future__ import annotations

import ctypes
import sys
from pathlib import Path

WM_COMMAND = 0x0111
THUMB_CLICKED = 0x1800
THUMB_PREVIOUS = 0x5351
THUMB_TOGGLE = 0x5352
THUMB_NEXT = 0x5353


class WindowsTaskbar:
    def __init__(self):
        register = ctypes.windll.user32.RegisterWindowMessageW
        register.argtypes = (ctypes.c_wchar_p,)
        register.restype = ctypes.c_uint
        self.created_message = register("TaskbarButtonCreated")
        self.dll = None
        self.handle = None
        self.snapshot = None

    def attach(self, hwnd):
        self.close()
        if self.dll is None:
            try:
                dll = ctypes.WinDLL(str(Path(sys.executable).with_name("stoctave-smtc.dll")))
                dll.stoctave_taskbar_open.argtypes = (ctypes.c_void_p,)
                dll.stoctave_taskbar_open.restype = ctypes.c_void_p
                dll.stoctave_taskbar_close.argtypes = (ctypes.c_void_p,)
                dll.stoctave_taskbar_close.restype = None
                dll.stoctave_taskbar_update.argtypes = (ctypes.c_void_p,) + (ctypes.c_int,) * 4 + (ctypes.c_wchar_p,) * 3
                dll.stoctave_taskbar_update.restype = ctypes.c_int
            except (AttributeError, OSError):
                return
            self.dll = dll
        self.handle = self.dll.stoctave_taskbar_open(hwnd)

    def update(self, state, labels):
        snapshot = state + labels
        if self.handle and self.snapshot != snapshot:
            if self.dll.stoctave_taskbar_update(self.handle, *snapshot):
                self.snapshot = snapshot

    def close(self):
        if self.handle:
            self.dll.stoctave_taskbar_close(self.handle)
            self.handle = None
        self.snapshot = None
