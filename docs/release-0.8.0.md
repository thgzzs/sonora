# Stoctave 0.8.0

Drop an album into a watched folder and Stoctave can pick it up while you listen. Local playback stays offline by default.

## Library

- On supported filesystems, Stoctave groups bursts of folder changes and checks the affected directories and new subfolders. Changes that arrive during a scan or maintenance job wait for the same worker.
- Startup and manual rescans still check every watched folder. Full checks run every 30 minutes. Locations that disappear or exceed the system watch limit retry every three minutes. Use **Add music → Rescan music folders** if a network share or an in-place edit sends no notification.
- A canceled ReplayGain album measurement restarts the full album pass. A two-track FLAC regression check reproduced the same gain and peak after a restart and verified that the source files stayed unchanged.

## Listening history

If an opt-in ListenBrainz submission loses its reply, the player holds that listen for review across restarts. Check your account history before retrying it from **Settings → Library → ListenBrainz**. Pending listens are filtered again before transmission. The token stays in memory.

## Installation

- **Windows x64** — Use the portable ZIP for in-app updates from 0.7.1, or extract the ZIP or smaller 7z in a fresh folder and run `Stoctave/Stoctave.exe`. For 0.7.0 and earlier, follow the [manual upgrade steps](https://github.com/thgzzs/stoctave-player/blob/v0.8.0/docs/windows.md#upgrade-from-the-old-archive-layout).
- **Debian 13** — Install `stoctave_0.8.0_all.deb` with apt. The Python wheel and source archive require system GStreamer and PyGObject.
- Compare downloads with `SHA256SUMS`. The Windows size report lists compressed and extracted sizes.

[Benchmark protocol](https://github.com/thgzzs/stoctave-player/blob/v0.8.0/docs/benchmarks.md) · [Remaining verification and roadmap](https://github.com/thgzzs/stoctave-player/issues/17)
