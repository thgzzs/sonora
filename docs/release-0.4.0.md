# Sonora 0.4.0

## Playback controls

- The seek bar shows the song’s waveform, with played and upcoming audio distinguished by color. Click to seek or drag to preview the target time and release to seek once. The timeline remains usable without a waveform.
- The volume control shows the current percentage and stays visible in compact layouts. Mute preserves the previous level. The default in-app volume shortcuts are Ctrl+Up and Ctrl+Down.
- Waveform analysis runs on one cancellable background decoder. Recent waveforms are cached in memory, and the Now Playing inspector stays in place during volume changes. Waveform display can be turned off in Settings.

## Visual identity

- Sonora has an original ribbon mark, matching light and dark logo lockups, and a new app icon. The Windows executable bundles seven icon sizes for the taskbar, Explorer and shortcuts. See the [brand assets](https://github.com/thgzzs/sonora/tree/v0.4.0/docs/brand).

## Packages

The portable Windows x64 ZIP and the smaller 7z archive both include Sonora.exe and the same runtime. Extract either archive before launching the executable. The release also includes a Debian package, a Python wheel and a source archive. The Windows executable is unsigned.

Release CI checks native Windows launch, FLAC playback and waveform analysis, and runs the Linux test suite. Physical audio output and exclusive or bit-perfect modes remain outside these checks.
