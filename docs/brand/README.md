# Stoctave brand assets

The original S-shaped ribbon surrounds a pulse. The desktop renders the mark with the current theme accent, and the exported lockups pair it with the Stoctave name in Geist.

| Asset | Use |
| --- | --- |
| [Lavender lockup](stoctave-light.png) | Transparent version for dark backgrounds |
| [Indigo lockup](stoctave-dark.png) | Transparent version for light backgrounds |
| [App icon](../../src/sonora/sonora.png) | 256 px PNG used by the desktop launcher |
| [Windows icon](../../packaging/sonora.ico) | Seven rendered sizes from 16 to 256 px |
| [Brand cover](stoctave-cover.webp) | Original frosted-glass S ribbon illustration |

Regenerate the lockups and icons with `PYTHONPATH=src python tools/draw_icon.py` from the project root. The mark is defined in [brand.py](../../src/sonora/brand.py).
