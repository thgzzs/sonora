# Stoctave Player brand assets

An eight-sided open frame surrounds four sound bars. The desktop renders the mark with the current theme accent, while the exported lockups use the bundled Geist typeface.

| Asset | Use |
| --- | --- |
| [Lavender lockup](stoctave-light.png) | Transparent version for dark backgrounds |
| [Indigo lockup](stoctave-dark.png) | Transparent version for light backgrounds |
| [App icon](../../src/sonora/sonora.png) | 256 px PNG used by the desktop launcher |
| [Windows icon](../../packaging/sonora.ico) | Seven rendered sizes from 16 to 256 px |
| [Brand cover](stoctave-cover.webp) | Dark artwork for project pages |

Regenerate the assets with `PYTHONPATH=src python tools/draw_icon.py` from the project root. The mark is defined in [brand.py](../../src/sonora/brand.py).
