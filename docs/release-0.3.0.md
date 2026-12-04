# Sonora 0.3.0

## Included packages

- Windows x64 portable ZIP. Extract the entire archive and open `Sonora/Sonora.exe`.
- Debian package. Install with `sudo apt install ./sonora_0.3.0_all.deb`.
- Python wheel and source distribution for environments with the documented Qt and GStreamer dependencies.

## Changes

- Album covers stay square at different window widths and are rendered at the display’s pixel ratio. Portrait layouts give the library or playback inspector the full content area. The compact transport keeps its extra controls in a menu.
- Dark, Light and OLED themes share a coordinated surface and text palette. Custom accents retain their decorative tint while text and controls receive a readable accent. Interface text can scale from 85% to 155%.
- Tracks can have a rating or artwork override. Listening history records individual plays. The library can check byte-identical copies, files that have moved or returned, and artwork that is no longer referenced.
- Playlists support folders, custom artwork, filtered browsing, date and rating rules, and undo or redo before saving order changes. Search supports artist, album, genre, title, codec, year and rating fields.
- Settings now offer source buffering, three spectrum presets, a focus view, tray controls where available, appearance presets and navigation visibility. Local lyrics support LRC offsets, enhanced timestamps and synchronized ID3 lyrics.
- The track table retains up to six pages of tracks while scrolling. Artwork caching is capped by image size, and periodic session saves avoid rewriting the full queue.

## Verification and limits

All 18 Linux tests passed. Window tests also passed at 150% display scaling, and the Debian package and wheel each played a FLAC file through a software sink. With 100,000 synthetic catalog entries, indexed search took 0.55 ms at the median and 1.0 ms at the 95th percentile in the Linux benchmark.

Physical audio output, exclusive and bit-perfect modes, crossfade, CUE tracks, macOS builds, Windows signing, and system media-session integration remain open.

## Local Windows package

The Windows ZIP reuses the previously tested Windows x64 runtime from Sonora 0.2.1 and replaces the application files. The archive, launcher architecture and bundled source were checked. The revised application has not had a native Windows run in this release session.
