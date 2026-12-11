"""Update the application files in a compatible Stoctave Windows x64 runtime ZIP."""
from __future__ import annotations

import argparse
import re
import shutil
import struct
import tomllib
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
PREFIX = re.compile(r"Stoctave/runtime/lib/python3\.\d+/site-packages/stoctave/")


def repack(runtime, output):
    source_dir = ROOT / "src" / "stoctave"
    with ZipFile(runtime) as installed:
        entries = installed.namelist()
        roots = {match[0] for name in entries if (match := PREFIX.match(name))}
        if len(set(entries)) != len(entries) or any(PurePosixPath(name).is_absolute() or
                ".." in PurePosixPath(name).parts or "\\" in name or ":" in name for name in entries):
            raise ValueError("The runtime archive contains duplicate or unsupported paths.")
        if len(roots) != 1 or "Stoctave/Stoctave.exe" not in entries:
            raise ValueError("Select an extracted Stoctave portable Windows ZIP as the runtime.")
        launcher = installed.read("Stoctave/Stoctave.exe")
        if launcher[:2] != b"MZ":
            raise ValueError("The launcher is not a Windows executable.")
        pe = struct.unpack_from("<I", launcher, 0x3c)[0]
        if launcher[pe:pe + 6] != b"PE\0\0\x64\x86":
            raise ValueError("The launcher is not Windows x64.")
        root = next(iter(roots))
        files = [path for path in source_dir.rglob("*")
                 if path.is_file() and path.name != "version.txt" and path.suffix in (".py", ".png", ".ttf", ".txt")]
        temporary = output.with_suffix(".tmp")
        if output.exists() or temporary.exists():
            raise FileExistsError(f"Choose an unused output path: {output}")
        try:
            with ZipFile(temporary, "x", compression=ZIP_DEFLATED, compresslevel=5) as archive:
                for item in installed.infolist():
                    if item.filename.startswith(root) or item.filename in {"Stoctave/README.txt", "Stoctave/RELEASE-NOTES.md"}:
                        continue
                    if item.is_dir():
                        archive.writestr(item, b"")
                    else:
                        with installed.open(item) as source, archive.open(item, "w") as destination:
                            shutil.copyfileobj(source, destination, 256 * 1024)
                for file in files:
                    archive.write(file, root + file.relative_to(source_dir).as_posix())
                version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
                archive.writestr(root + "version.txt", version + "\n")
                archive.write(ROOT / "docs" / "unreleased.md", "Stoctave/RELEASE-NOTES.md")
                archive.writestr("Stoctave/README.txt", "Extract the entire ZIP, then open Stoctave.exe. "
                                 "Keep the runtime folder beside it. See RELEASE-NOTES.md for verification details.\n")
            with ZipFile(temporary) as archive:
                if archive.testzip() is not None:
                    raise ValueError("The updated archive failed its CRC check.")
                for file in files:
                    if archive.read(root + file.relative_to(source_dir).as_posix()) != file.read_bytes():
                        raise ValueError(f"Mismatched application file: {file.name}")
            temporary.rename(output)
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("output", type=Path)
    options = parser.parse_args()
    repack(options.runtime, options.output)
