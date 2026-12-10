# Contributing to Stoctave Player

Follow the source setup and test commands in the [README](README.md). Use `--data-dir` with a disposable path when testing migrations or destructive library operations.

Keep Qt presentation, library operations, and audio concerns in their respective modules. When changing playback, include the source format, sink configuration, and observed behavior in bug reports. Describe what part of the signal path was measured whenever making an audio quality claim.

Linux changes should cover keyboard use, a compact window, first launch, and a populated library where applicable. Add focused regression tests for changes affecting the catalog, queue, seek or output state. The integration suite generates test audio locally.

Include the source and license for proposed artwork or other third-party assets. Keep the default installation offline and avoid bundling music or artwork that contributors cannot redistribute.
