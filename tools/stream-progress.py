#!/usr/bin/env python3
"""Stream an archive without modifying its bytes; report source-transfer telemetry to stderr."""
import argparse
import os
import sys
import time


def stream(path, part, out, report, clock=time.monotonic):
    total = os.stat(path).st_size
    if total <= 0:
        raise ValueError("empty transfer source")
    started = last = clock()
    sent = 0
    report(f"MANAGER_TRANSFER|{part}|0|{total}|0|-1")
    with open(path, "rb") as source:
        while True:
            block = source.read(256 * 1024)
            if not block:
                break
            out.write(block)
            out.flush()
            sent += len(block)
            if sent > total:
                raise ValueError("archive size changed during transfer")
            now = clock()
            if now - last >= 1 or sent == total:
                speed = int(sent / max(now - started, 0.001))
                eta = (max(0, total - sent) + speed - 1) // speed if speed else -1
                report(f"MANAGER_TRANSFER|{part}|{sent}|{total}|{speed}|{eta}")
                last = now
    if sent != total:
        raise ValueError("archive size changed during transfer")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("part", choices=("root", "data"))
    p.add_argument("path")
    args = p.parse_args()
    try:
        stream(args.path, args.part, sys.stdout.buffer,
               lambda line: print(line, file=sys.stderr, flush=True))
    except BrokenPipeError:
        # Downstream failed. Never report a successful transfer or retry the write.
        return 1
    except (OSError, ValueError) as ex:
        print(f"MANAGER_TRANSFER_FAILED: {type(ex).__name__}", file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
