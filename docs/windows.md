# Stoctave Player for Windows x64

Extract the portable ZIP or the smaller 7z archive and open `Sonora/Sonora.exe`. Windows 11 24H2 supports extracting 7z in File Explorer. On Windows 10, use the ZIP or extract the 7z with an archive tool such as 7-Zip. Leave the `runtime` directory beside the executable. Use **Add music** to index your files or folders. Stoctave Player uses the default Windows audio device initially. The output menu exposes devices reported by GStreamer.

The Windows package is unsigned. It bundles the runtime and loads it from the directory containing Sonora.exe, so no separate setup for Python, Qt, or GStreamer is needed. The application is portable. By default your catalog and preferences are stored under the current user’s application data directory. Use `--data-dir` to choose another storage location.

## Upgrade from Sonora 0.6.1

When the first Stoctave Player release is available, quit Sonora from the player or tray and extract the official ZIP to a new folder. Launch `Sonora/Sonora.exe` there. If you used `--data-dir`, launch with that same path. The Qt profile, catalog, application ID, and system credential namespaces retain their previous identifiers, so the new launcher looks in the same locations. Back up your catalog before the first launch of the new build.

The Sonora 0.6.1 updater accepts only the original repository’s literal asset URL. GitHub now returns asset URLs under the renamed repository, which requires this one-time ZIP installation. Stoctave Player’s updater accepts the renamed repository and continues to check the published SHA-256.

## Desktop integration

Minimize, maximize or restore, and close are in the upper-right corner of Sonora. Drag the open area beside them to move the window, double-click it to maximize or restore, or drag an outside edge to resize. The full-screen button stays at the right end of the playback controls.

Hover over Stoctave Player's taskbar entry to access previous, play/pause and next in its thumbnail. A window hidden via **Keep playing when the window is closed** uses the notification-area menu until restored.

When Stoctave Player exits, its launcher closes the per-launch Windows job that contains the bundled interpreter and its helper processes. **Quit** in the notification-area menu exits a player configured to close to the tray.

The Windows archive includes Python, the Qt modules Stoctave Player uses, GStreamer and the libraries needed by their plug-ins. The native workflow rebuilds shared FFmpeg DLLs from a pinned release, with audio decoding, local file demuxing and the library interfaces required by the GStreamer plug-in. The full MSYS2 FFmpeg stays on the build host to generate fixtures and establish the reference decoder registry. The staged portable runtime keeps only DLLs reached from its imports and verifies that no full FFmpeg DLL is substituted. The licensed source reference and build options ship in `third-party-licenses/sonora-ffmpeg`.

The Debian package declares runtime components as system dependencies. The Windows package omits Qt test bindings, the offscreen test plug-in, Python development modules, and encoder- or test-only plug-ins. The solid 7z and ZIP contain the same runtime. The Windows workflow publishes an unpacked size, archive sizes, SHA-256 hashes, runtime-group totals and the largest files alongside its test artifacts. Shared DLLs are counted once.

## Build and verification

The [Windows workflow](https://github.com/thgzzs/stoctave-player/actions/workflows/windows.yml) uses a Windows x64 runner and MSYS2 UCRT64 dependencies. It builds the Windows media-session bridge with the Windows SDK and runs the executable from the actual extracted ZIP. Each of 14 fixtures must produce decoded audio buffers and advance through playback. The WAV and FLAC checks also require a waveform. The WAV check applies a light palette during playback, minimizes the window, and exercises native pause, seek and play messages. CI also checks decoded PCM, looks for processes remaining after normal exit, and verifies interpreter shutdown after terminating its launcher. Windows shell routing and sound through a physical device require the checks below.

The release workflow generates the 7z from the tested ZIP and extracts both archives to compare their contents byte for byte before publishing.

See [the Stoctave Player repository](https://github.com/thgzzs/stoctave-player) for source code and build scripts. The portable bundle includes the MSYS2 package manifest and accompanying dependency notices.

## Physical verification matrix

Use the portable CI build on a physical Windows 10 or 11 PC in an interactive desktop session. Use a separate test profile (`Sonora.exe --data-dir C:\Temp\sonora-hardware`) and a few known local fixtures with visible album art. Record the Stoctave Player commit, Windows build, GStreamer version, drivers, endpoints and actual result for each row. The hosted runner can exercise native APIs, but has no interactive physical endpoints for these checks.

| Pending check | Equipment and test | Expected result |
| --- | --- | --- |
| Windows shell and physical transport | A multimedia keyboard and a headset with transport buttons. Play an album with art; check the Windows media flyout while minimized and in the tray. Use play, pause, next, previous, and supported seek/stop with a second media app open. Close Sonora. | Correct title, artwork and playback state. Each action occurs once on the selected session. The session disappears when Stoctave Player exits. |
| Windows taskbar thumbnail | An interactive Explorer desktop. Hover over the taskbar entry, click previous, play/pause, and next while minimized, and verify the icon and disabled states when the queue reaches its end. Restart Explorer and restore Stoctave Player from the tray. | The thumbnail controls appear for the taskbar window and rebuild when Explorer recreates the entry. Play/pause updates its icon. The hosted workflow exercises the native message path. |
| Endpoint selection and USB DAC | A USB DAC with a known format range or display and a second playback endpoint. Switch while playing 44.1 kHz and 96 kHz material, unplug the chosen endpoint, reconnect it, and restart Sonora. | Playback recovers at the same track and approximate position on the default endpoint. The chosen device stays saved. The displayed sink format agrees with the negotiated sink input. Record the hardware rate separately. |
| Bluetooth and power | An A2DP headset and, if available, a Bluetooth speaker. Disconnect and reconnect, exercise the headset controls, change profile, and sleep/wake the PC during playback. Change the OS default while Stoctave Player uses the system-default setting. | Audio returns or presents a clear recoverable error. The track and queue remain intact. The output menu and transport reflect the active endpoint or state. |
| Removable library | A removable NTFS/exFAT drive with a watched music folder and saved playlists and history. Unplug it, rescan, reconnect it and repeat with a changed drive letter. | Unavailable files keep their IDs and user data. Rescan restores the original location and folder relinking handles a new letter after review. The software test covers an unavailable folder and its return. |
| WASAPI Exclusive | A USB DAC and known-supported sample formats. Probe the packaged sink with the endpoint idle and occupied, then try an unsupported format. Test returning to shared output after a failure. | Exclusive opens only when explicitly requested and reflects the actual negotiated state. Unsupported or busy endpoints produce a clear error and allow shared-mode recovery. Stoctave Player keeps shared output as the default and currently leaves exclusive mode disabled. |
| Bit-perfect output | A DAC or interface with a verified digital capture path. Use known PCM, disable DSP, ReplayGain and resampling, and set software volume to unity. Capture output and align the PCM samples with the source before comparing. | The captured samples match the reference exactly for each claimed format and endpoint configuration. Software sink equality alone covers decoding and routing within Sonora. |

The format shown in Stoctave Player is the negotiated input to a GStreamer sink. The Windows mixer, driver, endpoint or DSP can change the downstream signal.
