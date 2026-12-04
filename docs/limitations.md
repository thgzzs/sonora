# Release coverage and remaining work

See the [0.3.0 release notes](release-0.3.0.md) for this release’s checks and [benchmarks](benchmarks.md) for the measurement method.

| Area | Current coverage | Remaining work |
| --- | --- | --- |
| Audio output | GStreamer device selection, sink input caps where exposed, configurable source buffering, ten-band EQ, tagged ReplayGain, balance, preamp, volume, and three spectrum sizes. FLAC and gapless progression are tested through a software sink. | Verify physical audio output, exclusive modes, DAC sample rates, and bit-perfect operation. Add crossfade, CUE tracks and normalization for untagged music. Expand codec and gapless test coverage. |
| Library | Incremental imports, path deduplication, byte-identical copy detection, artwork overrides, ratings, individual listening events, and browsing by multiple artists and genres. Library maintenance checks file availability and prunes unused artwork. | Expand tag coverage and handling of offline or temporarily unavailable locations. |
| Playlists | Manual and rule-based playlists, folders, artwork, filtering, date and rating rules, and order-edit undo and redo before saving. Local playlist import, export, and queue management. | Add undo and redo for edits already committed, including multi-playlist operations. |
| Now playing | Inspector, focus view, fullscreen and mini player, lyrics, technical metadata and spectrum. Local lyrics support LRC offsets, enhanced timestamps, and supported synchronized ID3 lyrics. | Add waveforms and test the lyrics interface with assistive technology. |
| Search and appearance | Indexed partial matching, structured filters, suggestions, keyboard navigation, focus styling, and saved page positions. Three surface and text palettes, readable custom accents, 85–155% text scaling, and responsive navigation, artwork and transport controls. | Add typo tolerance and broader screen-reader and physical multi-monitor checks. |
| Customization and integration | Importable appearance presets, navigation visibility, in-window shortcuts, a Qt tray menu where available, and Linux desktop file associations. | Add global shortcuts, MPRIS and other system media integrations, and an extension API. |
| Platforms | A Debian package, Python packages, and a portable Windows x64 ZIP. | Run this revision on native Windows, sign the launcher and add macOS packaging. |
| Performance | Batched indexing, a bounded track page cache and in-memory artwork cache, disk artwork pruning, and FTS when available. | Run sustained playback and scrolling tests with 100,000 tracks and compare under identical hardware and desktop conditions. |
