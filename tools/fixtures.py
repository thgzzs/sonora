"""Generate original, disposable test music and artwork for integration screenshots."""
from __future__ import annotations

import argparse
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RECORDS = [
    ("Low Orbit", "Mara Vale", "Ambient", "2024", ("Sea of Tranquility", "Soft Magnetism", "Radiant Drift")),
    ("Still Life in Blue", "Northline", "Jazz", "2022", ("Field Notes", "Blue Hour", "Overpass")),
    ("Slow Geography", "Yara Sol", "Instrumental", "2023", ("The Salt Road", "Dunes at First Light", "Atlas")),
    ("Weather Forms", "Glass Meridian", "Electronic", "2025", ("Pressure Lines", "Signal Fold", "Echolocation")),
    ("After the Rain", "Iona Grey", "Ambient", "2026", ("Silver Distance", "A Place Without Wind", "The Quiet Hours")),
]


def cover(index, name, artist, target):
    palettes = [
        ((15, 18, 39), (175, 85, 155), (244, 149, 148)), ((7, 32, 51), (28, 135, 172), (124, 227, 213)),
        ((60, 26, 29), (189, 82, 53), (250, 204, 141)), ((25, 25, 55), (105, 95, 183), (233, 206, 255)),
        ((11, 28, 35), (50, 117, 107), (171, 224, 184)),
    ]
    dark, middle, light = palettes[index]
    size = 384
    result = Image.new("RGB", (size, size), dark)
    pixels = result.load()
    for y in range(size):
        for x in range(size):
            nx, ny = x / size, y / size
            ring = math.hypot(nx - .52, ny - (.36 + index * .029))
            ridge = .22 * math.cos((nx * 4 + ny * 5 + index) * math.pi)
            waves = .52 + .37 * math.sin((ny + ridge + ring * (.9 + index / 4)) * (12 + 2 * index))
            amount = max(0, min(1.0, waves * waves * (.98 - ring) + .13))
            grain = ((x * 43 + y * 69 + (x ^ y) * 13) % 41) / 41 - .5
            core = max(0, 1 - ring * 4) ** 2
            pixels[x, y] = tuple(round(max(0, min(255, a + (b-a)*amount + (c-b)*core + grain*22)))
                                 for a, b, c in zip(dark, middle, light))
    art = ImageDraw.Draw(result, "RGBA")
    art.rectangle((17, 17, size-17, size-17), outline=(255,255,255,125), width=1)
    for radius in (54, 56, 86, 99 + index * 6):
        art.ellipse((192 - radius, 160 - radius, 192 + radius, 160 + radius), outline=(*light, 146), width=1)
    art.rectangle((0, 288, 384, 384), fill=(*dark, 218))
    font = ImageFont.load_default(size=21)
    small = ImageFont.load_default(size=13)
    art.text((21, 310), name.upper(), fill=(251, 249, 246), font=font)
    art.text((22, 340), artist.upper(), fill=(*light, 255), font=small)
    result.save(target, quality=88)


def generate(root, seconds=12):
    root.mkdir(parents=True, exist_ok=True)
    for index, (album, artist, genre, year, titles) in enumerate(RECORDS):
        folder = root / album
        folder.mkdir(exist_ok=True)
        cover(index, album, artist, folder / "cover.jpg")
        rate = 96000 if index == len(RECORDS) - 1 else 44100
        for number, title in reversed(list(enumerate(titles, 1))):
            file = folder / f"{number:02} {title}.flac"
            if file.exists():
                continue
            frequency = 196 + index * 32 + number * 12
            source = f"sine=frequency={frequency}:sample_rate={rate}:duration={seconds + number}"
            tags = {
                "title": title, "artist": artist, "album_artist": artist, "album": album,
                "genre": genre, "date": year, "track": str(number),
            }
            envelope = "volume='0.62*(0.12+0.88*abs(sin(t*1.11))*abs(sin(t*4.2+0.8)))':eval=frame"
            command = ["ffmpeg", "-loglevel", "error", "-nostdin", "-y", "-f", "lavfi", "-i", source,
                       "-af", envelope, "-ac", "2", "-sample_fmt", "s32", "-c:a", "flac"]
            for tag, value in tags.items():
                command.extend(["-metadata", f"{tag}={value}"])
            subprocess.run([*command, str(file)], check=True)
        (folder / f"01 {titles[0]}.lrc").write_text(
            "[00:00.00]An original Stoctave test recording\n[00:03.50]Synchronized lyric fixture\n", encoding="utf-8")
    return root


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--seconds", type=int, default=12)
    options = parser.parse_args()
    generate(options.directory, options.seconds)
