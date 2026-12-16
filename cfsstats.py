#!/usr/bin/env python3
import re
import sys

PRIORITY = [0, 0, -5, 5 ]

PATTERN = re.compile(
    r"pid=(\d+)\s+nice=(-?\d+)\s+arrival=(\d+)\s+first_run=(\d+)\s+duration=(\d+)\s+"
    r"completion=(\d+)\s+switches=(\d+)"
)

def main(path):
    rows = []

    with open(path) as f:
        for line_number, line in enumerate(f, 1):
            match = PATTERN.search(line)
            if match:
                pid, nice, arrival, first_run, duration, completion, switches = map(
                    int, match.groups()
                )
                rows.append((arrival, first_run, duration, completion, switches))
            elif line.strip():
                print(f"Skipping unrecognized line {line_number}: {line.rstrip()}",
                      file=sys.stderr)

    if len(rows) != len(PRIORITY):
        print(f"Found {len(rows)} records but expected {len(PRIORITY)}.",
              file=sys.stderr)
        sys.exit(1)

    print("  PID     Workload      Runtime     Response   Turnaround      Waiting Switches    Run%")
    for i, ((arrival, first_run, duration, completion, switches), workload) \
            in enumerate(zip(rows, PRIORITY), 1):
        response = first_run - arrival
        turnaround = completion - arrival
        waiting = turnaround - duration
        run_pct = 100 * duration / turnaround if turnaround else 0

        print(f"{i:>5}  {workload:>11}  {duration:>11}  {response:>11}  "
              f"{turnaround:>11}  {waiting:>11}  {switches:>7}  "
              f"{run_pct:>5.1f}%")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "logfile.txt")

