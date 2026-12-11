"""Use the platform credential store when it is available."""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys


def password_for(profile, password=None):
    identity = "\0".join((profile.id, profile.url, profile.username)).encode()
    # Keep the credential-store namespace so existing server passwords remain available.
    target = f"Sonora/MusicServer/{hashlib.sha256(identity).hexdigest()}"
    try:
        if sys.platform == "win32":
            return windows_password(target, profile.username, password)
        if sys.platform.startswith("linux") and os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
            return linux_password(target, password)
    except (OSError, UnicodeError, subprocess.SubprocessError):
        pass
    return None


def linux_password(target, password):
    tool = shutil.which("secret-tool")
    if tool is None:
        return None
    arguments = ["lookup"] if password is None else ["store", "--label=Stoctave music server"]
    result = subprocess.run([tool, *arguments, "application", "Sonora", "account", target],
                            input="" if password is None else password, encoding="utf-8",
                            capture_output=True, timeout=4, check=False)
    if result.returncode:
        return None
    return result.stdout.removesuffix("\n") if password is None else True


def windows_password(target, username, password):
    import ctypes
    from ctypes import wintypes

    class Credential(ctypes.Structure):
        _fields_ = [
            ("Flags", wintypes.DWORD), ("Type", wintypes.DWORD),
            ("TargetName", wintypes.LPWSTR), ("Comment", wintypes.LPWSTR),
            ("LastWritten", wintypes.FILETIME), ("CredentialBlobSize", wintypes.DWORD),
            ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)), ("Persist", wintypes.DWORD),
            ("AttributeCount", wintypes.DWORD), ("Attributes", ctypes.c_void_p),
            ("TargetAlias", wintypes.LPWSTR), ("UserName", wintypes.LPWSTR),
        ]

    generic = 1
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    pointer = ctypes.POINTER(Credential)
    if password is None:
        advapi.CredReadW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(pointer))
        advapi.CredReadW.restype = wintypes.BOOL
        advapi.CredFree.argtypes = (ctypes.c_void_p,)
        advapi.CredFree.restype = None
        result = pointer()
        if not advapi.CredReadW(target, generic, 0, ctypes.byref(result)):
            return None
        try:
            return ctypes.string_at(result.contents.CredentialBlob, result.contents.CredentialBlobSize).decode("utf-8")
        finally:
            advapi.CredFree(result)
    blob = password.encode("utf-8")
    if len(blob) > 2560:
        return None
    data = (ctypes.c_ubyte * len(blob)).from_buffer_copy(blob)
    credential = Credential(Type=generic, TargetName=target, CredentialBlobSize=len(data),
                            CredentialBlob=data, Persist=2, UserName=username)
    advapi.CredWriteW.argtypes = (pointer, wintypes.DWORD)
    advapi.CredWriteW.restype = wintypes.BOOL
    return bool(advapi.CredWriteW(ctypes.byref(credential), 0))
