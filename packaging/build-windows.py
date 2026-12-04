"""Collect a portable Windows application from the MSYS2 UCRT64 prefix."""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

# GStreamer selects these components by name at runtime.
PLUGINS = """
aiff apetag app audioconvert audiofx audiomixer audioparsers audiorate audioresample
autodetect coreelements equalizer faad flac gio id3demux isomp4 libav matroska
level mpg123 ogg opus opusparse playback replaygain spectrum taglib typefindfunctions volume
vorbis wavpack wavparse wasapi wasapi2
""".split()
REQUIRED = {"aiff", "apetag", "app", "audioconvert", "audioresample", "coreelements", "flac", "level", "playback",
            "typefindfunctions", "wavpack"}
PYTHON_DEV = {"site-packages", "test", "idlelib", "tkinter", "turtledemo", "ensurepip", "distutils", "venv", "pydoc_data"}
COPY_IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "*.a", "*.lib", "*.h", "_test*.pyd",
                                     "_ctypes_test*.pyd", "_tkinter*.pyd", "xxlimited*.pyd")


def copy_item(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, destination, dirs_exist_ok=True, ignore=COPY_IGNORE)
    else:
        shutil.copy2(source, destination)


def package(prefix, out, repo):
    runtime = out / "runtime"
    if out.exists():
        raise FileExistsError(f"Choose a new staging directory: {out}")
    files = []

    def install(source, relative=None):
        destination = runtime / (relative or source.relative_to(prefix))
        copy_item(source, destination)
        if destination.is_dir():
            files.extend(n for n in destination.rglob("*") if n.suffix.lower() in {".exe", ".dll", ".pyd"})
        elif destination.suffix.lower() in {".exe", ".dll", ".pyd"}:
            files.append(destination)
        return destination

    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    source_lib = prefix / "lib" / version
    target_lib = Path("lib") / version
    ignored = set(COPY_IGNORE(source_lib, [item.name for item in source_lib.iterdir()])) | PYTHON_DEV
    for item in source_lib.iterdir():
        if item.name not in ignored and not item.name.startswith("config-"):
            install(item)
    modules = source_lib / "site-packages"
    for name in ("gi", "shiboken6", "mutagen"):
        library = modules / name
        install(library)
    for metadata in modules.glob("mutagen-*.dist-info"):
        install(metadata)
    # The portable executable imports only these three Qt bindings.
    for item in (modules / "PySide6").iterdir():
        if item.suffix == ".py" or item.name == "support" or any(
            item.name.startswith(module + ".") and item.suffix.lower() == ".pyd"
            for module in ("QtCore", "QtGui", "QtWidgets")
        ):
            install(item)
    for item in (repo / "src" / "sonora").iterdir():
        if item.suffix in {".py", ".png"} or item.name == "fonts":
            install(item, target_lib / "site-packages" / "sonora" / item.name)
    for name in ("python.exe", "pythonw.exe"):
        install(prefix / "bin" / name)
    # GI typelibs load shared libraries at runtime, independently of the PE import table.
    for item in (prefix / "lib" / "girepository-1.0").glob("*.typelib"):
        if item.name.startswith(("Gst", "GLib-", "GObject-", "GModule-", "Gio-", "GIRepository-")):
            install(item)
    for pattern in ("libgstreamer-1.0-*.dll", "libgstpbutils-1.0-*.dll", "libgirepository-*.dll",
                    "libglib-2.0-*.dll", "libgobject-2.0-*.dll", "libgio-2.0-*.dll", "libgmodule-2.0-*.dll"):
        for item in (prefix / "bin").glob(pattern):
            install(item)
    gst = prefix / "lib" / "gstreamer-1.0"
    available = set()
    for name in PLUGINS:
        matches = list(gst.glob(f"*gst{name}.dll"))
        for item in matches:
            install(item)
            available.add(name)
    if not REQUIRED <= available or not ({"wasapi", "wasapi2"} & available):
        raise RuntimeError(f"Required GStreamer components missing: {REQUIRED - available}; available: {sorted(available)}")
    scanner = next(path for path in prefix.rglob("gst-plugin-scanner.exe") if path.is_file())
    install(scanner, Path("libexec/gstreamer-1.0") / scanner.name)

    platforms = next(item.parent for item in prefix.rglob("qwindows.dll"))
    for group, names in {"platforms": ("qwindows.dll",), "imageformats": ("qjpeg.dll", "qwebp.dll", "qico.dll")}.items():
        for name in names:
            plugin = platforms.parent / group / name
            if plugin.is_file():
                install(plugin, Path("share/qt6/plugins") / group / name)
    lookup = {item.name.lower(): item for item in (prefix / "bin").iterdir() if item.suffix.lower() == ".dll"}
    linked = set()
    objdump = shutil.which("objdump")
    if not objdump:
        raise RuntimeError("Install UCRT64 binutils before packaging.")
    while files:
        binary = files.pop()
        if binary in linked:
            continue
        linked.add(binary)
        imports = subprocess.check_output([objdump, "-p", str(binary)], text=True, encoding="utf-8", errors="replace")
        for dependency in re.findall(r"DLL Name: (\S+)", imports, re.IGNORECASE):
            source = lookup.get(dependency.lower())
            if source is not None:
                destination = runtime / "bin" / source.name
                if not destination.exists():
                    install(source)

    # MSYS2 records package names, corresponding build recipes and license notices.
    notices = prefix / "share" / "licenses"
    if notices.is_dir():
        copy_item(notices, out / "third-party-licenses")
    packages = subprocess.check_output(["pacman", "-Q"], text=True, encoding="utf-8")
    (out / "third-party-packages.txt").write_text(
        "MSYS2 packages in the build environment, including build-time tools.\n"
        "Package pages, upstream links and build recipes: https://packages.msys2.org/\n"
        "Build environment and Sonora source: https://github.com/thgzzs/sonora\n\n" + packages, encoding="utf-8")
    copy_item(repo / "LICENSE", out / "LICENSE")
    copy_item(repo / "docs" / "windows.md", out / "README.txt")
    copy_item(repo / "packaging" / "sonora.ico", out.parent / "sonora.ico")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    package(args.prefix.resolve(), args.output.resolve(), Path(__file__).resolve().parents[1])


if __name__ == "__main__":
    main()
