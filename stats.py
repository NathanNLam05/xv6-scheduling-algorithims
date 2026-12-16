#!/usr/bin/env python3
import re
import sys

WORKLOAD = [10_000_000, 1_000, 500_000_000, 0, 1_240,
            843, 21_111, 4_320, 10_010_000, 32]

_CORE_METRICS_PATTERN = (
    r"arrival=(?P<arrival>-?\d+)\s+first_run=(?P<first_run>-?\d+)\s+"
    r"duration=(?P<duration>-?\d+)\s+completion=(?P<completion>-?\d+)\s+"
    r"context_switches=(?P<switches>-?\d+)"
    r"(?:\s+runnable=(?P<runnable>-?\d+))?"
    r"(?:\s+job_length=(?P<job_length>-?\d+))?"
    r"(?:\s+nice=(?P<nice>-?\d+))?"
    r"(?:\s+tickets=(?P<tickets>-?\d+))?"
)

TEST_ALGO_PATTERN = re.compile(
    r"test=(?P<test>\S+)\s+algo=(?P<algo>\S+)\s+pid=(?P<pid>\d+)\s+"
    r"workload=(?P<workload>\d+)\s+" + _CORE_METRICS_PATTERN
)

ALGO_PATTERN = re.compile(
    r"algo=(?P<algo>\S+)\s+pid=(?P<pid>\d+)\s+"
    r"workload=(?P<workload>\d+)\s+" + _CORE_METRICS_PATTERN
)

LEGACY_PATTERN = re.compile(_CORE_METRICS_PATTERN)

HEADER = (
    f"{'PID':>4}  {'Workload':>10}  {'JobLen':>10}  {'Nice':>4}  {'Tickets':>7}  "
    f"{'Runtime':>10}  {'Response':>10}  {'Turnaround':>11}  {'Waiting':>10}  "
    f"{'Runnable':>10}  {'Switches':>8}  {'Run%':>6}"
)


def _opt_int(val):
    return int(val) if val is not None else None


def _fmt_opt(val, width):
    return f"{val:>{width}}" if val is not None else f"{'-':>{width}}"


def _extract_row(match, pid=None, workload=None):
    return (
        pid if pid is not None else int(match.group("pid")),
        workload if workload is not None else int(match.group("workload")),
        _opt_int(match.group("job_length")),
        _opt_int(match.group("nice")),
        _opt_int(match.group("tickets")),
        int(match.group("arrival")),
        int(match.group("first_run")),
        int(match.group("duration")),
        int(match.group("completion")),
        int(match.group("switches")),
        _opt_int(match.group("runnable")),
    )


def print_table(f, rows):
    f.write(HEADER + "\n")
    for (
        pid,
        workload,
        job_length,
        nice,
        tickets,
        arrival,
        first_run,
        duration,
        completion,
        switches,
        runnable,
    ) in rows:
        response = first_run - arrival
        turnaround = completion - arrival
        waiting = turnaround - duration
        run_pct = 100.0 * duration / turnaround if turnaround else 0.0
        response = first_run - arrival
        turnaround = completion - arrival
        waiting = turnaround - duration
        run_pct = 100.0 * duration / turnaround if turnaround else 0.0
        f.write(
            f"{pid:>4}  {workload:>10}  {_fmt_opt(job_length, 10)}  "
            f"{_fmt_opt(nice, 4)}  {_fmt_opt(tickets, 7)}  {duration:>10}  "
            f"{response:>10}  {turnaround:>11}  {waiting:>10}  "
            f"{_fmt_opt(runnable, 10)}  {switches:>8}  {run_pct:>5.1f}%\n"
        )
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
                test_name, algo = m_ta.group("test"), m_ta.group("algo")
                if test_name not in test_groups:
                    test_groups[test_name] = ({}, [])
                    test_order.append(test_name)
                algos_map, algos_list = test_groups[test_name]
                if algo not in algos_map:
                    algos_map[algo] = []
                    algos_list.append(algo)
                algos_map[algo].append(_extract_row(m_ta))
                continue

            m_algo = ALGO_PATTERN.search(line)
            if m_algo:
                algo = m_algo.group("algo")
                if algo not in algo_groups:
                    algo_groups[algo] = []
                    algo_order.append(algo)
                algo_groups[algo].append(_extract_row(m_algo))
                continue

            m_leg = LEGACY_PATTERN.search(line)
            if m_leg:
                idx = len(legacy_rows) + 1
                wl = WORKLOAD[idx - 1] if idx <= len(WORKLOAD) else 0
                legacy_rows.append(_extract_row(m_leg, pid=idx, workload=wl))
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
