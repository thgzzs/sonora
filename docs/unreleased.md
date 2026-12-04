# Unreleased

## Playback

- On Windows, the portable build registers an operating-system media session. Now Playing shows the title, artist, album and available artwork. The session accepts play, pause, next, previous, stop and seek commands. The app retains its in-window media-key shortcuts when the bridge is unavailable.
- The engine stages the next file before playback begins. Software tests cover exact PCM across a FLAC-to-WAV transition, decoder output across additional formats, recovery after malformed audio, and gain changes at the next stream boundary.
- Sonora indexes single-file and multi-file CUE sheets as logical tracks. Each logical track has its own playlist, history and rating identity. Playback and seeking honor INDEX 01 boundaries. Standard playlist export references the original audio files for CUE entries.
- The track menu can measure ReplayGain for selected files or an entire available album. Analysis uses GStreamer’s ReplayGain algorithm at an 89 dB reference and caches a gain and analyzed sample peak separately from file tags. To write these values to FLAC tags, choose the separate preview-and-save action. Album mode uses a common album gain when available, followed by track gain or unity if no gain is available. The cached fallback gain is constrained using the analyzed peak and positive preamp.
- When the monitor reports that a selected audio device was removed, playback reopens at the current position on the system default. The preferred device stays saved. Sonora reports its return and lets you choose when to switch back.

## Library

- Rescans distinguish missing files from unavailable locations. An unambiguous filesystem identity or previously verified content hash can relink a move while keeping its track ID and history. In **Music locations and backup**, use **Relink selected…** to map a watched folder to a new location. Uncertain or conflicting matches stay available for review.
- Tag editing shows before-and-after values for each file. Artist and genre fields accept semicolon-separated values. Saving stages a sibling copy and replaces the source after checking it again for changes. Files with hard links, read-only files, and files locked against replacement can be skipped with a per-file error. Successful changes are reindexed. CUE titles and performers are edited in the CUE sheet.
- **Cancel library work** is available in the Add music menu while a scan or maintenance job is active. Completed batches are kept. Tag analysis, file copy and tag saves run off the UI and audio threads.

## Verification limits

The Windows verification matrix covers the remaining device and output checks. ReplayGain analysis currently covers mono and stereo source files. CUE segment playback is bounded at the decoder, and individual CUE transitions can involve a decoder restart. CUE segment ReplayGain analysis and external playlist segment interchange remain open.
