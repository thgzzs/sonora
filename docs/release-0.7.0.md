# Stoctave 0.7.0

Stoctave plays local files, internet radio, and music from connected servers. Local playback and library search work offline.

## Library and backups

- Preview available and missing music folders before restoring a backup. Map a moved folder and review which files matched. Stoctave validates and stages the database and artwork before replacing the current catalog.
- Undo or redo the last saved playlist addition, reorder, or removal. Order and duplicate occurrences carry across restarts.
- Similar search ranks indexed candidates before it limits the results. Exact local search and filename or folder searches still use their existing paths.
- Portable playlists keep local and CUE tracks, server tracks, Audius tracks, and radio references in order. Imports let you map moved folders and link server profiles. Server credentials and temporary stream URLs stay out of exports.

## Explore and enrichment

- Discover searches Audius or the selected music server. Radio can import and export saved-station lists. The Links tab holds Bandcamp and Mixcloud bookmarks and opens public ListenBrainz recommendations.
- Browse OpenSubsonic libraries with Navidrome, Koel, Ampache, and Airsonic-Advanced. Navidrome supports one-way playlist copies with an omission preview for entries from other sources.
- **Identify this file** can use an installed Chromaprint helper and a user-supplied AcoustID application key. The tag-search fallback goes through MusicBrainz. Review recording, release, and tag changes before saving. Local lyrics can be attached separately.
- ListenBrainz submissions are opt-in. The token lasts for the session. The bounded queue preserves pending listens and their original timestamps until you reconnect to the same account.

## Updating

- Windows x64 packages ship as a self-contained ZIP and a smaller 7z. Use the one-time manual ZIP install when upgrading from 0.6.1. Existing catalogs and credential lookup identities use the same locations. [Windows installation and upgrade](https://github.com/thgzzs/stoctave-player/blob/main/docs/windows.md#upgrade-from-061)
- Linux downloads include the Debian package, Python wheel, and source archive. The Debian package uses the distribution’s Qt and GStreamer packages.
- Jamendo remains gated on provider permission and verification. Physical drive and audio-device checks and live credentialed enrichment checks remain tracked. [Library and Windows checks](https://github.com/thgzzs/stoctave-player/issues/3) · [Online checks](https://github.com/thgzzs/stoctave-player/issues/11)
