# Performance and audio verification

Measurements were taken on Debian 13 x86-64 with an AMD EPYC 9V74 host, Python 3.13.5, PySide6 6.10.3, and GStreamer 1.26.2. Qt used its offscreen platform. The measurements reflect a development sandbox and warm OS file caches.

| Workload | Observed |
| --- | ---: |
| Fresh Python process to first drawn Qt window, median of 7 launches | 233 ms |
| Empty-library desktop resident memory after initial draw, median of 7 launches | 82.7 MiB |
| Indexed exact substring search of 100,000 synthetic rows, median of 31 queries | 0.49 ms |
| Indexed search at the 95th percentile | 0.86 ms |
| Headless Sonora engine, 13-second 96 kHz, 24-bit, stereo FLAC, clocked GStreamer null sink | 32.1 MiB peak and median of the second half, 13.18 seconds observed |

Reproduce with `tools/fixtures.py` and `tools/benchmark.py` from a working Sonora environment:

```sh
.venv/bin/pip install Pillow
.venv/bin/python tools/fixtures.py /tmp/sonora-fixtures
QT_QPA_PLATFORM=offscreen .venv/bin/python tools/benchmark.py \
  --audio "/tmp/sonora-fixtures/After the Rain/01 Silver Distance.flac"
```

The test suite compared decoded PCM with the known reference bytes at a GStreamer software sink. A second test transferred two consecutive copies using the gapless pipeline and verified both complete PCM sequences. Qt workflow tests checked enrollment of two local tracks, search, transport activation with Enter, queue, favorites, playlist persistence, position seeking, and restart with paused session restore. The spectrum test also checked that actual audio produced 32 measured bands. A separate check routed playback successively to two named ALSA null PCMs using the device-selection adapter. The device discovery interface used test entries for that check. These checks cover the software path. Physical devices, exclusive mode, audible transitions, graphics frame rate, and true cold-boot startup were unavailable in the sandbox.

## Audacious comparison

With both players set to an ALSA null PCM and reading the same FLAC, the median of three headless runs was 0.19 s wall time, 201 ms combined process CPU time, and 31.7 MiB peak RSS for the Sonora/GStreamer harness. Audacious 4.4.2 was 0.03 s wall time, 29.3 ms CPU time, and 16.8 MiB peak RSS. The null PCM consumes data without a physical audio clock. This measurement is useful for the cost of process startup and uncapped decoding and does not measure normal playback efficiency or an equivalent desktop experience.

To reproduce, configure Audacious to use ALSA output, point `ALSA_CONFIG_PATH` to a temporary ALSA config with `pcm.!default { type null }`, install the GStreamer ALSA plug-in, and add `--audio-only --alsa --audacious /usr/bin/audacious` to the benchmark command.
