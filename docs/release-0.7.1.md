# Stoctave 0.7.1

This release updates the library layouts and desktop typography and completes the Stoctave package rename.

## Library and player

- Page headings, navigation, buttons, and track text use consistent Geist typography. Playback timers, durations, and compact audio readouts use Geist Mono.
- Artists opens in a responsive grid with circular placeholders and track counts. Its List preference is saved independently of Albums, and Unknown artist remains accessible.
- Artist pages bring release rows and tracks closer to the top. On wider album pages the cover sits beside the tracks. On narrower pages it moves into the header, preserving track selection.
- Song rows highlight across the full width and reveal a Play or Pause control on hover. Accent swatches sit in one row, and app notifications can be turned off in Settings.

## Connected music

- Discover is the home for online search, radio, and music servers. Compatible servers can expose recently added, most played, favorite, and genre album views.
- Find lyrics checks the connected server before trying LRCLIB. A failed server track can offer a matching local copy for playback while keeping the saved server reference.
- ListenBrainz preserves the original start time when a pending listen is submitted.

## Updating

- On Windows, extract the new Stoctave ZIP or 7z to a fresh folder for the one-time upgrade from 0.7.0 or earlier. The new launcher is `Stoctave.exe`. Existing profiles stay in their usual locations. [Windows installation and upgrade](https://github.com/thgzzs/stoctave-player/blob/main/docs/windows.md)
- On Linux, the package and command are now named `stoctave`. The release includes a Debian package, Python wheel, and source archive.
