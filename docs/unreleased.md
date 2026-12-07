# Unreleased

## Desktop interface

- Settings fill the player window with Appearance, Audio, Desktop and Shortcuts tabs. Appearance previews theme, accent and scale before applying. English and Brazilian Portuguese can be selected without restarting. The sidebar wordmark uses the same bundled Geist Semibold as the exported Sonora lockup.
- Dark, light and OLED restore the original lavender defaults. Custom accents still tint neutral surfaces across the waveform, navigation, settings, fallback artwork and running app icon. The window has rounded corners in restored frameless mode. Library and Settings animations fade current content and respect reduced-motion settings.
- The desktop transport shows previous, play/pause, next, shuffle and repeat, followed by the timeline, track information and volume/output controls. Narrow windows wrap those groups into two rows. Settings forms wrap and the equalizer reflows at larger text sizes. Play and pause update transport state without rebuilding track or inspector widgets.
- The seek timeline reveals a taller waveform above and below the line on hover, keyboard focus, or while seeking. Reduced-motion mode shows and hides it immediately. The button beside the timeline opens a floating ten-band equalizer with vertical sliders and a preset selector. Band changes apply while listening and are stored with the profile.
- In **Settings → Desktop**, enable **Keep playing when the window is closed** to send Sonora to the notification area. The tray menu restores the player, controls playback or quits. This setting is available when the desktop provides a system tray.
- The Windows taskbar thumbnail offers previous track, play/pause and next track. The buttons follow playback and queue state. The notification area retains its separate controls when the player is hidden there.
- The Song page keeps artwork and file details in the main pane when showing the current track. The Playing inspector keeps the output, processing and queue information visible. Album pages use a compact cover and show tagged disc and track numbers without repeating the album title in every row.
- Linux exposes player state, metadata and media controls through the local MPRIS session bus when one is available.

## Playback

- Master volume and mute use an explicit audio stage that is retained across song changes and initialized to the saved gain when the DSP chain changes. Tests verify actual sample levels across gapless handoffs and manual reloads.
- Waveform analysis uses its own audio-only decode pipeline. The Windows preview tests repeated Matroska waveform generation while playing the same file through a software sink, separately from the extracted player's codec checks.
- On Windows, the portable build registers an operating-system media session. Now Playing shows the title, artist, album and available artwork. The session accepts play, pause, next, previous, stop and seek commands. The app retains its in-window media-key shortcuts when the bridge is unavailable.
- The engine stages the next file before playback begins. Software tests cover exact PCM across a FLAC-to-WAV transition, decoder output across additional formats, recovery after malformed audio, and gain changes at the next stream boundary.
- Sonora indexes single-file and multi-file CUE sheets as logical tracks. Each logical track has its own playlist, history and rating identity. Playback and seeking honor INDEX 01 boundaries. Adjacent tracks in the same file can reuse the decoder on automatic advance. Standard playlist export references the original audio files for CUE entries.
- The track menu can measure ReplayGain for selected files, CUE segments or an entire available album. Analysis uses GStreamer’s ReplayGain algorithm at an 89 dB reference and caches a gain and analyzed sample peak separately from file tags. The explicit preview-and-save action supports FLAC and Ogg Vorbis. Album mode uses a common album gain when available, followed by track gain or unity if no gain is available. The cached fallback gain is constrained using the analyzed peak and positive preamp.
- When the monitor reports that a selected audio device was removed, or its sink reports a resource error, playback reopens at the current position on the system default. The preferred device stays saved. Sonora reports its return and lets you choose when to switch back.

## Library

- Album and folder pages and smart playlists can be pinned to Home. **Edit pins** reorders or removes pins. Smart playlist pins open the saved filter, so they continue to reflect the current library.
- **Play file…** in Add music indexes and plays the selected file without adding a watched folder. **Add audio files…** continues to index files for later. Manual playlists show unavailable occurrences in their saved order. **Play all** skips an unavailable opening track and leaves it in the queue.
- Drag tracks from a library or playlist table into the open **Queue**. Select several queued tracks to drag them together, press Alt+Up or Alt+Down to move them, or press Delete to remove them. The queue menu can undo a removal or clear, and save the current track and the remaining order as a playlist with duplicate occurrences. Tracks marked unavailable stay in the queue and are skipped when advancing to an available track.
- Rescans distinguish missing files from unavailable locations. In **Music locations and backup**, **Relink folder…** previews the two paths and counts matched, missing, and conflicting tracks. Confirmed matches commit together and keep their track IDs and history. An unavailable track's menu offers a retry and, for watched sources, a route to locate the folder. **Review replacement…** compares a single audio file candidate. Two already-indexed entries keep their own IDs.
- Tag editing shows before-and-after values for each file. Artist and genre fields accept semicolon-separated values. Saving stages a sibling copy and replaces the source after checking it again for changes. Files with hard links, read-only files, and files locked against replacement can be skipped with a per-file error. Successful changes are reindexed. CUE titles and performers are edited in the CUE sheet.
- **Cancel library work** is available in the Add music menu while a scan or maintenance job is active. Completed batches are kept. Tag analysis, file copy and tag saves run off the UI and audio threads.

## Verification limits

The Windows verification matrix covers the remaining device and output checks. ReplayGain analysis currently covers mono and stereo source files. A canceled album scan can be restarted as a full album measurement, and completed track scans are reused. CUE continuation still uses a boundary seek, and sample-exact tests measure decoded PCM rather than wall-clock audio continuity. A different source or gain can require a decoder restart. External playlist segment interchange remains open.
