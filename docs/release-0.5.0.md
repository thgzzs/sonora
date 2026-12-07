# Sonora 0.5.0

- The translucent player bar distinguishes repeat off, repeat queue, and repeat one. Play and pause have more depth across light and dark themes. A subtle live spectrum sits behind the track title and can be disabled in **Settings → Audio**.
- **Ctrl+Shift+F** opens or leaves Focus mode. Focus and full screen use the current album cover as a blurred backdrop. The floating equalizer has live vertical sliders, presets, and its own button beside the output control.
- Dropdown selections and track lists follow the player’s rounded surfaces. Brazilian Portuguese now covers more playback, playlist, tag editing, and library operations.
- Selecting an individual song preserves the existing queue. **Play all** starts a collection. Queue changes, folder relinking, offline track handling, and batch tag previews preserve existing catalog identities and metadata.
- The Windows portable player has native media transport controls and taskbar buttons, an audio-only FFmpeg build, and shared-mode WASAPI app volume. The bundled playback engine handles CUE segments, ReplayGain, gapless transitions, and broader audio formats. Linux exposes transport through MPRIS.

Download the Windows x64 ZIP or compact 7z, or use the Debian package on Linux. Windows archives include the offline runtime. The release includes checksums, a Windows size report, the Python wheel, and source.

See the [Windows verification matrix](https://github.com/thgzzs/sonora/blob/main/docs/windows.md) for physical device checks still open. Shared-mode WASAPI is the default.
