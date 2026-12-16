#!/usr/bin/env python3
import re
import sys

WORKLOAD = [10_000_000, 1_000, 500_000_000, 0, 1_240,
            843, 21_111, 4_320, 10_010_000, 32]

TEST_ALGO_PATTERN = re.compile(
    r"test=(\S+)\s+algo=(\S+)\s+pid=(\d+)\s+workload=(\d+)\s+"
    r"arrival=(-?\d+)\s+first_run=(-?\d+)\s+duration=(-?\d+)\s+"
    r"completion=(-?\d+)\s+context_switches=(-?\d+)(?:\s+runnable=(-?\d+))?"
)

ALGO_PATTERN = re.compile(
    r"algo=(\S+)\s+pid=(\d+)\s+workload=(\d+)\s+"
    r"arrival=(-?\d+)\s+first_run=(-?\d+)\s+duration=(-?\d+)\s+"
    r"completion=(-?\d+)\s+context_switches=(-?\d+)(?:\s+runnable=(-?\d+))?"
)

LEGACY_PATTERN = re.compile(
    r"arrival=(-?\d+)\s+first_run=(-?\d+)\s+duration=(-?\d+)\s+"
    r"completion=(-?\d+)\s+context_switches=(-?\d+)(?:\s+runnable=(-?\d+))?"
)

HEADER = (
    f"{'PID':>4}  {'Workload':>10}  {'Runtime':>10}  {'Response':>10}  "
    f"{'Turnaround':>11}  {'Waiting':>10}  {'Runnable':>10}  "
    f"{'Switches':>8}  {'Run%':>6}"
)


def print_table(f, rows):
    f.write(HEADER + "\n")
    for pid, workload, arrival, first_run, duration, completion, switches, runnable in rows:
        response = first_run - arrival
        turnaround = completion - arrival
        waiting = turnaround - duration
        run_pct = 100.0 * duration / turnaround if turnaround else 0.0
        runnable_str = f"{runnable:>10}" if runnable is not None else f"{'-':>10}"
        f.write(
            f"{pid:>4}  {workload:>10}  {duration:>10}  {response:>10}  "
            f"{turnaround:>11}  {waiting:>10}  {runnable_str}  {switches:>8}  "
            f"{run_pct:>5.1f}%\n"
        )

def main(path):
    test_groups = {}
    test_order = []
    algo_groups = {}
    algo_order = []
    legacy_rows = []

    with open(path, encoding="utf-8", errors="replace") as f:
        for line_number, line in enumerate(f, 1):
            m_ta = TEST_ALGO_PATTERN.search(line)
            if m_ta:
                test_name, algo = m_ta.group(1), m_ta.group(2)
                pid, workload, arrival, first_run, duration, completion, switches = map(
                    int, m_ta.groups()[2:9]
                )
                runnable = int(m_ta.group(10)) if m_ta.group(10) is not None else None
                if test_name not in test_groups:
                    test_groups[test_name] = ({}, [])
                    test_order.append(test_name)
                algos_map, algos_list = test_groups[test_name]
                if algo not in algos_map:
                    algos_map[algo] = []
                    algos_list.append(algo)
                algos_map[algo].append(
                    (pid, workload, arrival, first_run, duration, completion, switches, runnable)
                )
                continue

            m_algo = ALGO_PATTERN.search(line)
            if m_algo:
                algo = m_algo.group(1)
                pid, workload, arrival, first_run, duration, completion, switches = map(
                    int, m_algo.groups()[1:8]
                )
                runnable = int(m_algo.group(9)) if m_algo.group(9) is not None else None
                if algo not in algo_groups:
                    algo_groups[algo] = []
                    algo_order.append(algo)
                algo_groups[algo].append(
                    (pid, workload, arrival, first_run, duration, completion, switches, runnable)
                )
                continue

            m_leg = LEGACY_PATTERN.search(line)
            if m_leg:
                arrival, first_run, duration, completion, switches = map(
                    int, m_leg.groups()[:5]
                )
                runnable = int(m_leg.group(6)) if m_leg.group(6) is not None else None
                idx = len(legacy_rows) + 1
                wl = WORKLOAD[idx - 1] if idx <= len(WORKLOAD) else 0
                legacy_rows.append(
                    (idx, wl, arrival, first_run, duration, completion, switches, runnable)
                )
            elif line.strip():
                print(f"Skipping unrecognized line {line_number}: {line.rstrip()}",
                      file=sys.stderr)

    if test_order:
        with open("logfile_stats.txt", "a", encoding="utf-8") as f:
            for t_idx, test_name in enumerate(test_order):
                if t_idx > 0:
                    f.write("\n")
                f.write(f"==================== TEST: {test_name} ====================\n")
                algos_map, algos_list = test_groups[test_name]
                for a_idx, algo in enumerate(algos_list):
                    if a_idx > 0:
                        f.write("\n")
                    f.write(f"=== {algo} ===\n")
                    print_table(f, algos_map[algo])
        return

    if algo_order:
        with open("logfile_stats.txt", "a", encoding="utf-8") as f:
            for i, algo in enumerate(algo_order):
                if i > 0:
                    f.write("\n")
                f.write(f"=== {algo} ===\n")
                print_table(f, algo_groups[algo])
        return

    if not legacy_rows:
        print("No scheduling records found.", file=sys.stderr)
        sys.exit(1)

    print_table(f, legacy_rows)


if __name__ == "__main__":
    with open("logfile_stats.txt", "w"): # clear logfile stats
        pass
    main(sys.argv[1] if len(sys.argv) > 1 else "logfile.txt")
