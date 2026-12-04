# Sonora for Windows x64

Extract the portable ZIP or the smaller 7z archive and open `Sonora.exe` from the extracted Sonora folder. Windows 11 24H2 supports extracting 7z in File Explorer. On Windows 10, use the ZIP or extract the 7z with an archive tool such as 7-Zip. Leave the `runtime` directory beside the executable. Use **Add music** to index your files or folders. Sonora uses the default Windows audio device initially. The output menu exposes devices reported by GStreamer.

The Windows package is unsigned. It bundles the runtime and loads it from the directory containing Sonora.exe, so no separate setup for Python, Qt, or GStreamer is needed. The application is portable. By default your catalog and preferences are stored under the current user’s application data directory. Use `--data-dir` to choose another storage location.

Minimize, maximize or restore, and close are in the upper-right corner of Sonora. Drag the open area beside them to move the window, double-click it to maximize or restore, or drag an outside edge to resize. The full-screen button stays at the right end of the playback controls.

The Windows archive includes Python, Qt, GStreamer, and the libraries needed by their plug-ins. The Debian package declares these as system dependencies. The 7z archive uses solid compression and extracts to the same files and disk footprint as the ZIP.

## Build and verification

The [Windows workflow](https://github.com/thgzzs/sonora/actions/workflows/windows.yml) uses a Windows x64 runner and MSYS2 UCRT64 dependencies. It runs the catalog, audio, and desktop tests on Windows, stages the portable runtime, and launches the packaged executable. The packaged smoke check opens a native Qt window, imports a test FLAC, and verifies that decoded audio both advances through a software sink and produces a waveform. The check also requires a WASAPI plug-in to be present. Sound through a physical Windows audio device is outside the CI environment.

The release workflow generates the 7z from the tested ZIP and extracts both archives to compare their contents byte for byte before publishing.

See [the Sonora repository](https://github.com/thgzzs/sonora) for source code and build scripts. The portable bundle includes the MSYS2 package manifest and accompanying dependency notices.
