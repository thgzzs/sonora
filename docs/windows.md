# Sonora for Windows x64

Extract the portable ZIP or the smaller 7z archive and open `Sonora.exe` from the extracted Sonora folder. Windows 11 24H2 supports extracting 7z in File Explorer. On Windows 10, use the ZIP or extract the 7z with an archive tool such as 7-Zip. Leave the `runtime` directory beside the executable. Use **Add music** to index your files or folders. Sonora uses the default Windows audio device initially. The output menu exposes devices reported by GStreamer.

The Windows package is unsigned. It bundles the runtime and loads it from the directory containing Sonora.exe, so no separate setup for Python, Qt, or GStreamer is needed. The application is portable. By default your catalog and preferences are stored under the current user’s application data directory. Use `--data-dir` to choose another storage location.

Minimize, maximize or restore, and close are in the upper-right corner of Sonora. Drag the open area beside them to move the window, double-click it to maximize or restore, or drag an outside edge to resize. The full-screen button stays at the right end of the playback controls.

The Windows archive includes Python, Qt, GStreamer, and the libraries needed by their plug-ins. The Debian package declares these as system dependencies. The 7z archive uses solid compression and extracts to the same files and disk footprint as the ZIP.

## Build and verification

The [Windows workflow](https://github.com/thgzzs/sonora/actions/workflows/windows.yml) uses a Windows x64 runner and MSYS2 UCRT64 dependencies. It builds the Windows media-session bridge with the Windows SDK, then runs the packaged executable against FLAC, WAV, AIFF, MP3, AAC, Vorbis and Opus fixtures. The smoke check requires a native media session, an available WASAPI plug-in, a progressing software sink and a waveform. Sound through a physical Windows audio device is outside the CI environment.

The release workflow generates the 7z from the tested ZIP and extracts both archives to compare their contents byte for byte before publishing.

See [the Sonora repository](https://github.com/thgzzs/sonora) for source code and build scripts. The portable bundle includes the MSYS2 package manifest and accompanying dependency notices.

## Physical verification matrix

| Check | Method | Status |
| --- | --- | --- |
| Windows system controls | Check metadata and artwork in Windows Now Playing. Exercise keyboard and headset transport buttons while minimized, with another media app open, and after closing Sonora. | Native session initialization tested in CI. Physical controls and shell presentation pending. |
| USB DAC | Play known sample rates and bit depths. Switch output, disconnect it while playing, and reconnect it. Compare continuity and the DAC’s actual rate with the source and Sonora’s negotiated sink input. | Physical DAC and reconnect tests pending. |
| Bluetooth | Try a headset and a speaker. Check disconnect, reconnect, profile changes and transport commands. | Physical Bluetooth tests pending. |
| WASAPI Exclusive | Confirm that the packaged endpoint can open in exclusive mode at supported rates and formats. Test an occupied endpoint, unsupported format and explicit shared-mode recovery. | The legacy GStreamer WASAPI sink exposes an exclusive property. Reliable endpoint behavior must be validated before enabling an app setting. |
| Bit-perfect output | Disable DSP, normalization and resampling. Set software volume to unity. Compare with a digital capture at the output or another valid endpoint measurement. | Exact decoded PCM observed at a software sink. Physical output verification pending. |

The format shown in Sonora is the negotiated input to a GStreamer sink. The Windows mixer, driver, endpoint or DSP can change the downstream signal.
