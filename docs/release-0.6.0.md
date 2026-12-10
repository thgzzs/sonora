# Sonora 0.6.0

## Explore

- The sidebar’s **Explore** page brings Audius, Internet radio, and Navidrome into the centre pane. Search and browse while keeping playback, the queue, and the inspector in view.
- Use the result actions to play, queue, favorite, rate, or add an item to a Sonora playlist. Manual playlists can mix local files, Audius tracks, Navidrome tracks, and live radio. Saved radio stations keep their identity when a directory stream changes address.
- Find a radio station by name or with country, language, and genre filters. **Play SomaFM Groove Salad** gives you a known station to try. **Open stream URL** accepts a direct audio URL or a station playlist. Sonora stores alternate station addresses and distinguishes common connection failures.
- Album and song lookup supports MusicBrainz release matches, Cover Art Archive artwork, and LRCLIB lyrics. MusicBrainz honors retry delays and gives a short temporary outage one retry. Online features run on demand and local playback works offline.

## Playback and desktop

- Lyrics wrap to the available width on Song and in the sidebar. Both views scroll smoothly and fade between timed lines. They pause automatic following briefly when you scroll by hand and honor Reduce motion.
- The full and compact spectrums share a normalized level scale and interpolate between samples with bounded redraws. The artwork glow fades around the colors at the cover’s edges. Queue artwork is optional.
- Windows portable playback uses the configured CA bundle and trusted Windows server roots. **Settings → About** shows release notes, version history, credits, and optional update checks. The portable updater verifies the published ZIP before staging it. Normal quit releases the bundled runtime.

## Packages

Download the Windows x64 ZIP or compact 7z. The Linux packages include a Debian package, a Python wheel, and source. Checksums and a Windows package size report are attached.

Hosted Windows and Linux checks cover the packaged runtime, playback, radio fallback, and existing library migration. Physical Windows headset, DAC, and removable-drive checks remain tracked separately.
