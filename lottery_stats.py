
#!/usr/bin/env python3
import re
import sys

PATTERN = re.compile(
    r"run=(\d+).+workload=(\d+).+tickets=(\d+).+arrival=(\d+).+first_run=(\d+).+"
    r"duration=(\d+).+completion=(\d+).+context_switches=(\d+)"
)

def main(path):
    rows = []

    with open(path) as f:
        for line_number, line in enumerate(f, 1):
            match = PATTERN.search(line)
            if match:
                run, workload, tickets, arrival, first_run, duration, completion, switches = map(
                    int, match.groups()
                )
                rows.append((run, workload, tickets, arrival, first_run, duration, completion, switches))
            elif line.strip():
                print(f"Skipping unrecognized line {line_number}: {line.rstrip()}",
                      file=sys.stderr)

    # Group rows by run
    runs = {}
    for row in rows:
        runs.setdefault(row[0], []).append(row)

    for run, processes in sorted(runs.items()):

        print(f"=========================== RUN NUMBER {run} ===========================")
        print("Tickets   Workload  Runtime   Response   Turnaround   Waiting   Switches   Run%")

        for (run, workload, tickets, arrival, first_run, duration, completion, switches) in processes:
            response = first_run - arrival
            turnaround = completion - arrival
            waiting = turnaround - duration
            run_pct = 100 * duration / turnaround if turnaround else 0

            print(f"{tickets:>7}  {workload:>8}  {duration:>7}  {response:>8}  "
                f"{turnaround:>12}  {waiting:>8}  {switches:>8}  "
                f"{run_pct:>5.1f}%")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "logfile.txt")
