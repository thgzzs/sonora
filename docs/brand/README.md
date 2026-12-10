# Stoctave brand assets

The S-shaped ribbon and its central pulse sit inside a slim octagonal frame. The desktop renders the mark with the current theme accent, and the exported lockups pair it with the Stoctave name in Geist.

| Asset | Use |
| --- | --- |
| [Lavender lockup](stoctave-light.png) | Transparent version for dark backgrounds |
| [Indigo lockup](stoctave-dark.png) | Transparent version for light backgrounds |
| [App icon](../../src/sonora/sonora.png) | 256 px PNG used by the desktop launcher |
| [Windows icon](../../packaging/sonora.ico) | Seven rendered sizes from 16 to 256 px |
| [Brand cover](stoctave-cover.webp) | Octagonal ribbon with a soft halo and concentric rings |

Regenerate the lockups, icons, and cover with `PYTHONPATH=src python tools/draw_icon.py` from the project root. The mark is defined in [brand.py](../../src/sonora/brand.py).
