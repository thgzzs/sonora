"""Optional Windows media session with a coalescing worker off the GUI thread."""
from __future__ import annotations

import ctypes
import sys
from pathlib import Path
from threading import Condition, Thread

MEDIA_MESSAGE = 0x8350


class WindowsMedia:
    def __init__(self, hwnd):
        self.ready = None
        self.hwnd = hwnd
        self._condition = Condition()
        self._pending = None
        self._closed = False
        Thread(target=self._run, name="Stoctave media session").start()

    def update(self, metadata, state):
        with self._condition:
            if not self._closed and self.ready is not False:
                self._pending = metadata, state
                self._condition.notify()

    def close(self):
        with self._condition:
            self._closed = True
            self._condition.notify()

    def _run(self):
        try:
            dll = ctypes.WinDLL(str(Path(sys.executable).with_name("stoctave-smtc.dll")))
            dll.stoctave_media_open.argtypes = (ctypes.c_void_p,)
            dll.stoctave_media_open.restype = ctypes.c_void_p
            dll.stoctave_media_close.argtypes = (ctypes.c_void_p,)
            dll.stoctave_media_close.restype = None
            dll.stoctave_media_metadata.argtypes = (ctypes.c_void_p,) + (ctypes.c_wchar_p,) * 4
            dll.stoctave_media_metadata.restype = None
            dll.stoctave_media_state.argtypes = (
                ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int64, ctypes.c_int64,
            )
            dll.stoctave_media_state.restype = None
            session = dll.stoctave_media_open(self.hwnd)
        except (AttributeError, OSError):
            self.ready = False
            return
        self.ready = bool(session)
        if not session:
            return
        last_metadata = last_state = None
        try:
            while True:
                with self._condition:
                    self._condition.wait_for(lambda: self._pending is not None or self._closed)
                    if self._closed:
                        return
                    metadata, state = self._pending
                    self._pending = None
                if metadata != last_metadata:
                    dll.stoctave_media_metadata(session, *metadata)
                    last_metadata = metadata
                if state != last_state:
                    dll.stoctave_media_state(session, *state)
                    last_state = state
        finally:
            dll.stoctave_media_close(session)
