"""Optional, path-free scan boundaries for the external process sampler."""
import json
import os
import time


def mark(phase, reason, count, **details):
    target = os.environ.get("STOCTAVE_SCAN_TRACE")
    if target:
        try:
            with open(target, "a", encoding="utf-8") as stream:
                print(json.dumps(dict(pid=os.getpid(), monotonic_ns=time.monotonic_ns(),
                                      phase=phase, reason=reason, paths=count, **details)), file=stream)
        except OSError:
            # Benchmark output must never prevent a library operation.
            pass
