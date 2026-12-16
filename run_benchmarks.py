#!/usr/bin/env python3
"""Run all scheduling algorithm test suites in xv6 via QEMU and save metrics to logfile.txt."""

import os
import re
import select
import subprocess
import sys
import time

METRIC_RE = re.compile(
    r"test=\S+\s+algo=\S+\s+pid=\d+\s+workload=\d+\s+"
    r"arrival=-?\d+\s+first_run=-?\d+\s+duration=-?\d+\s+"
    r"completion=-?\d+\s+context_switches=-?\d+\s+runnable=-?\d+\s+"
    r"job_length=-?\d+\s+nice=-?\d+\s+tickets=-?\d+"
)

# Split into batches across fresh QEMU boots so r_time() stays well below INT_MAX.
BATCHES = [
    ["mixed", "uniform", "twoprocs"],
    ["widespread", "ticketratios"],
    ["many26", "iobound"],
    ["rr_worst", "sjf_worst", "lottery_worst"],
    ["cfs_worst", "mlfq_worst"],
]


def run_batch(tests, timeout=240):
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

    collected = []
    try:
        boot_out, ok = read_until(b"\n$ ", 60)
        if not ok:
            print(boot_out, file=sys.stderr)
            print("Timed out waiting for xv6 shell prompt.", file=sys.stderr)
            return None

        for name in tests:
            print(f"Running schedbench {name} across all 6 algorithms (0=RR..5=MLFQ)...", flush=True)
            os.write(master, f"schedbench {name}\n".encode("utf-8"))
            out, ok = read_until(b"\n$ ", timeout)
            if not ok or "schedbench: DONE" not in out:
                print(out, file=sys.stderr)
                print(f"schedbench {name} did not complete cleanly.", file=sys.stderr)
                return None

            matched = 0
            for raw_line in out.replace("\r", "").splitlines():
                m = METRIC_RE.search(raw_line)
                if m:
                    collected.append(m.group(0))
                    matched += 1
            if matched == 0:
                print(out, file=sys.stderr)
                print(f"schedbench {name} produced no matching metric lines.", file=sys.stderr)
                return None
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
        os.close(master)

    return collected


def run_all(out_path):
    all_lines = []
    for idx, batch in enumerate(BATCHES, 1):
        print(f"Booting xv6 in QEMU (batch {idx}/{len(BATCHES)}: {', '.join(batch)})...", flush=True)
        lines = run_batch(batch)
        if lines is None:
            return 1
        all_lines.extend(lines)

    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        for line in all_lines:
            f.write(line + "\n")

    print(f"Saved {len(all_lines)} records to {out_path}.", flush=True)
    return 0


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "logfile.txt"
    if os.name == "nt":
        cmd = ["wsl", "python3", "run_benchmarks.py", out_path]
        sys.exit(subprocess.call(cmd))
    sys.exit(run_all(out_path))


if __name__ == "__main__":
    main()
