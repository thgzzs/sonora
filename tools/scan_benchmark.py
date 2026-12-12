"""Sample a running Stoctave process. Requires psutil only on the benchmark host."""
import argparse
import json
import platform
import time
from pathlib import Path


def snapshot(process):
    cpu = process.cpu_times()
    return dict(monotonic_ns=time.monotonic_ns(), cpu=cpu.user + cpu.system,
                rss=process.memory_info().rss, **process.io_counters()._asdict())


def samples(process, seconds):
    first = snapshot(process)
    yield first
    start = first["monotonic_ns"]
    second = 1
    while second <= seconds:
        target = start + second * 10**9
        time.sleep(max(0, (target - time.monotonic_ns()) / 10**9))
        row = snapshot(process)
        yield row
        second = max(second + 1, (row["monotonic_ns"] - start) // 10**9 + 1)


def summarize(rows, markers):
    start, end = rows[0], rows[-1]
    elapsed = (end["monotonic_ns"] - start["monotonic_ns"]) / 1e9
    keys = start.keys() - {"monotonic_ns", "rss"}
    scans = []
    opened = None
    for event in markers:
        if not start["monotonic_ns"] <= event["monotonic_ns"] <= end["monotonic_ns"]:
            continue
        if event["phase"] == "start":
            opened = event
        elif opened and opened["reason"] == event["reason"]:
            scans.append((opened, event))
            opened = None
    peak = {}
    for before, after in zip(rows, rows[1:]):
        lo, hi = before["monotonic_ns"], after["monotonic_ns"]
        if any(a["monotonic_ns"] < hi and b["monotonic_ns"] >= lo for a, b in scans):
            for key in keys:
                rate = (after[key] - before[key]) * 1e9 / (hi - lo)
                peak[key] = max(peak.get(key, 0), rate)
    return dict(elapsed_seconds=elapsed, intervals=len(rows) - 1,
                totals={key: end[key] - start[key] for key in keys},
                peak_rss_bytes=max(row["rss"] for row in rows),
                scan_window_peak_per_second=peak, scans=len(scans),
                successful_timer_scans=sum(a["reason"] == "timer" and not b["canceled"]
                                           and not b["failed"] for a, b in scans))


def events(trace, pid):
    return [marker for line in trace.read_text(encoding="utf-8").splitlines()
            if (marker := json.loads(line))["pid"] == pid]


def main():
    import psutil

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pid", type=int)
    parser.add_argument("trace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seconds", type=int, default=600)
    parser.add_argument("--baseline", action="store_true")
    for key in ("revision", "storage", "cache", "playback", "files", "folders"):
        parser.add_argument("--" + key, required=True)
    args = parser.parse_args()
    if args.seconds < 1:
        parser.error("Choose a positive number of seconds.")
    process = psutil.Process(args.pid)
    if not events(args.trace, args.pid):
        parser.error("No markers for this PID. Use the player process after startup indexing.")
    metadata = {k: v for k, v in vars(args).items() if k not in ("output", "trace")}
    with args.output.open("x", encoding="utf-8") as output:
        def record(**fields):
            print(json.dumps(fields), file=output, flush=True)
        record(metadata=metadata, os=platform.platform(), psutil=psutil.__version__)
        rows = []
        for row in samples(process, args.seconds):
            rows.append(row)
            record(sample=row)
        markers = events(args.trace, args.pid)
        summary = summarize(rows, markers)
        summary["dropped_samples"] = args.seconds - summary["intervals"]
        for marker in markers:
            if rows[0]["monotonic_ns"] <= marker["monotonic_ns"] <= rows[-1]["monotonic_ns"]:
                record(marker=marker)
        record(summary=summary)
    print(json.dumps(summary, indent=2))
    if args.baseline and summary["successful_timer_scans"] != 3:
        parser.error("Expected three completed timer scans. Repeat after startup indexing settles.")


if __name__ == "__main__":
    main()
