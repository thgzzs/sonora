# Sonora brand assets

The ribbon mark follows an S-shaped path around a pulse. The app draws the same mark in the current accent color in the sidebar. The exported lockups use the bundled Geist typeface.

| Asset | Use |
| --- | --- |
| [Lavender lockup](sonora-light.png) | Transparent version for dark backgrounds |
| [Indigo lockup](sonora-dark.png) | Transparent version for light backgrounds |
| [App icon](../../src/sonora/sonora.png) | Transparent 256 px PNG used by the app and on Linux |
| [Windows icon](../../packaging/sonora.ico) | Seven rendered sizes from 16 to 256 px |
| [Ribbon illustration](sonora-cover.webp) | Frosted-glass brand artwork |

The mark is drawn in [brand.py](../../src/sonora/brand.py). Regenerate the lockups and icons with `PYTHONPATH=src python tools/draw_icon.py` from the project root.

The illustration was generated with the built-in image generator using this prompt.

> Generate a premium standalone brand artwork for Sonora, an independent desktop music player. 3:2 landscape illustration for the open-source project brand page. Single large centered abstract S-shaped wave mark, built from two offset continuous rounded lavender ribbon strokes, with an indigo aperture and a pointed rhythm interruption at the negative-space center. Indicate dimensional frosted glass only through soft lavender edge highlights. Background very dark charcoal-indigo, with faint thin radiating acoustic ripples around the symbol, softly lit from violet and ice blue, spacious negative space at all edges. Precise geometric symmetry, crisp original contours, simple professional music software identity. No text, no typography, no letters beyond the abstract symbol, no UI mockup, no headphones, no pre-existing logos, no borders or watermark.
