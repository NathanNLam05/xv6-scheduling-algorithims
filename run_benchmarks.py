#!/usr/bin/env python3
"""Run all scheduling algorithms in xv6 via QEMU and save metrics to logfile.txt."""

import os
import re
import select
import subprocess
import sys
import time

METRIC_RE = re.compile(
    r"algo=\S+\s+pid=\d+\s+workload=\d+\s+"
    r"arrival=-?\d+\s+first_run=-?\d+\s+duration=-?\d+\s+"
    r"completion=-?\d+\s+context_switches=-?\d+"
)


def run_qemu_schedbench(out_path, timeout=240):
    import pty

    master, slave = pty.openpty()
    proc = subprocess.Popen(
        ["make", "qemu"],
        stdin=slave,
        stdout=slave,
        stderr=slave,
        close_fds=True,
    )
    os.close(slave)

    def read_until(marker, step_timeout):
        buf = b""
        deadline = time.time() + step_timeout
        while time.time() < deadline:
            r, _, _ = select.select([master], [], [], 0.2)
            if r:
                try:
                    chunk = os.read(master, 4096)
                except OSError:
                    break
                if not chunk:
                    break
                buf += chunk
                if marker in buf:
                    return buf.decode("utf-8", errors="replace"), True
        return buf.decode("utf-8", errors="replace"), False

    try:
        print("Booting xv6 in QEMU...", flush=True)
        boot_out, ok = read_until(b"\n$ ", 60)
        if not ok:
            print(boot_out, file=sys.stderr)
            print("Timed out waiting for xv6 shell prompt.", file=sys.stderr)
            return 1

        print("Running schedbench across all 6 algorithms (0=RR..5=MLFQ)...", flush=True)
        os.write(master, b"schedbench\n")
        bench_out, ok = read_until(b"\n$ ", timeout)
        if not ok:
            print(bench_out, file=sys.stderr)
            print("Timed out waiting for schedbench to finish.", file=sys.stderr)
            return 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
        os.close(master)

    lines = []
    for raw_line in bench_out.replace("\r", "").splitlines():
        m = METRIC_RE.search(raw_line)
        if m:
            lines.append(m.group(0))

    if not lines or "schedbench: DONE" not in bench_out:
        print(bench_out, file=sys.stderr)
        print("schedbench did not complete cleanly.", file=sys.stderr)
        return 1

    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        for line in lines:
            f.write(line + "\n")

    print(f"Saved {len(lines)} records to {out_path}.", flush=True)
    return 0


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "logfile.txt"
    if os.name == "nt":
        cmd = ["wsl", "python3", "run_benchmarks.py", out_path]
        sys.exit(subprocess.call(cmd))
    sys.exit(run_qemu_schedbench(out_path))


if __name__ == "__main__":
    main()
