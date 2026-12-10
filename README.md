# Stoctave Player

Your music. Pure and simple.

Stoctave Player, formerly Sonora, is a desktop music player for local files, radio, and music servers. It uses Qt 6 for the interface, SQLite for its catalog, and GStreamer for audio. It runs on Linux and Windows x64. Local playback requires no account or network connection. Geist and Geist Mono ship with the app.

![Stoctave Player library with the playback inspector](docs/sonora-library.webp)

[Sonora 0.6.1 release notes](docs/release-0.6.1.md) · [Development notes](docs/unreleased.md) · [Explore](docs/sonora-explore.webp) · [Radio](docs/stoctave-radio.webp) · [Lyrics](docs/sonora-lyrics.webp) · [Light theme](docs/sonora-light.webp) · [Focus mode](docs/sonora-focus.webp) · [Equalizer](docs/sonora-equalizer.webp) · [About](docs/stoctave-about.webp) · [Brand assets](docs/brand/README.md)

## Run on Windows x64

Download the Windows x64 ZIP or the smaller 7z archive from the [latest release](https://github.com/thgzzs/stoctave-player/releases/latest). Extract it and open `Sonora/Sonora.exe`. Leave the `runtime` folder next to it. Both downloads contain the same bundled Python, Qt, and GStreamer runtime. If you’re upgrading from Sonora 0.6.1, see the [one-time manual upgrade](docs/windows.md#upgrade-from-sonora-061).

## Install on Debian 13

Build the Debian package from a checkout with `./packaging/build-deb.sh`, then install it with:

```sh
sudo apt install ./dist/sonora_0.7.0_all.deb
sonora
```

The package declares desktop and GStreamer dependencies. Install the appropriate GStreamer output plug-in for your system. The optional `gstreamer1.0-libav` package enables additional decoders, such as the FFmpeg APE and WMA decoders. Decoder availability depends on your distribution.

### Run from source

On Debian 13 or Ubuntu 24.04:

```sh
sudo apt install python3-venv python3-gi gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 \
  gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-bad \
  gstreamer1.0-libav gstreamer1.0-pulseaudio ffmpeg
/usr/bin/python3 -m venv --system-site-packages .venv
.venv/bin/pip install -e .
.venv/bin/python -m sonora
```

Use the system Python when creating the environment so it can see the distribution’s PyGObject bindings. Use `--data-dir /path/to/data` to run with an isolated library. Audio files and music folders passed on the command line are indexed locally. Files passed directly also start playback.

## Use Stoctave Player

- Choose **Add music** to import files, watch a folder, or import an M3U, M3U8, or PLS playlist. Watched folders are rescanned at startup and every three minutes. The **Music locations and backup** dialog manages folders, missing files, and database and artwork backups.
- From a track’s context menu, play it, queue it, favorite it, add it to a playlist, or explicitly edit its file tags. Double-click a track or press Enter to play it. Ctrl+F opens local search. Use `path:"Live Demos"` to match a filename or folder, or enable **Include similar matches** to look for a near match when the exact search is empty.
- Use the plus button beside **Playlists** to create a manual or rules-based collection. **Manage playlist** lets you rename, duplicate, export, or reorder a manual playlist. **Export portable playlist** preserves mixed sources and duplicate entries in a `.stoctave.json` file. Import it from **Add music** and use the preview to map folders or link servers. **Undo last saved playlist edit** restores the previous order and removed occurrences until you save another edit or add tracks.
- The right pane switches between **Playing**, **Queue**, and **Lyrics**. Stoctave Player reads matching local `.lrc` and `.txt` files or supported embedded lyrics. Use **Attach lyrics file** on Song or Lyrics to select a different local file.
- **Settings** manages themes, density, accent, keyboard shortcuts, devices, ReplayGain, EQ, spectrum, balance, and preamp. The displayed source properties describe the indexed file. When available, sink caps describe what GStreamer negotiated at its sink input. They do not establish what the audio server or hardware delivers.
- The floating transport has an output menu and a full-screen view. Click its track title to open the full song page, including local lyrics and file details. The compact transport groups additional controls in the overflow menu. Settings also opens a mini player. Playback session, position, queue, and the volume are restored on restart. Playback waits for the listener to press Play.
- Drag the seek line to preview a time and release to seek. Hover or tab to the line to reveal its waveform. The **Equalizer** button to the left of **Audio output** opens ten vertical bands and presets. Volume and mute control Stoctave Player's playback independently of the equalizer. The default volume shortcuts are Ctrl+Up and Ctrl+Down. The waveform can be disabled in Settings.
- Press **Ctrl+Shift+F** for Focus mode with blurred album art behind the player, or press **F11** for full screen. The spectrum and waveform controls are in **Settings → Appearance**.
- Double-click a track or use its **Play** action to play it while preserving the upcoming queue. Use **Play all** to start a folder, album, or playlist in order.
- The Song and Album pages offer **Online lookup** for details, artwork, and lyrics. Use **Explore → Radio** to find a station or enter a direct stream or playlist URL. Select a station and choose **Check connection** to test its address. Stations play live, while the upcoming queue holds tracks. Online requests start from an explicit action.
- Open **Settings → About** for release notes and update checks. On Windows, the portable updater verifies the published ZIP and installs after Stoctave Player closes. Automatic checking is opt-in.
- Type a query in the main search bar and select **Search online**, or open **Explore → Discover**. The source selector defaults to Audius and also lists connected music servers. Queuing keeps a track reference. Stoctave Player resolves its audio when you play it.
- **Listening history** supports removing selected plays or clearing all history and play counts. **Settings → Library** links to history, watched folders, and backup controls.
- Use **Explore → Music servers** to browse a Navidrome collection. Queue its tracks beside local files, or save both in the same Stoctave Player playlist. Stoctave Player starts offline and keeps saved track references when the server is unavailable.

## Test and build

```sh
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests -v
.venv/bin/pip install build
.venv/bin/python -m build
./packaging/build-deb.sh
```

FFmpeg generates the integration test music and is optional at runtime. The screenshots were captured from the Qt application with generated recordings and artwork. Those recordings are absent from shipping builds. [First launch](docs/sonora-first-launch.webp) · [Song and lyrics](docs/sonora-track.webp) · [Playlist](docs/sonora-playlist.webp) · [Album and queue](docs/sonora-album-queue.webp) · [Compact view](docs/sonora-compact.webp) · [Portrait layout](docs/sonora-portrait.webp)

See [architecture](docs/architecture.md), [benchmarks](docs/benchmarks.md), [remaining work](docs/limitations.md), and [contributing](CONTRIBUTING.md). Stoctave Player is licensed under [GPL-3.0-or-later](LICENSE).
