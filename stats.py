#!/usr/bin/env python3
import os
import re
import struct
import sys

BSIZE = 1024
ROOTINO = 1
DIRSIZ = 14
NDIRECT = 12
FSMAGIC = 0x10203040
LOGBLOCKS = 30
CYCLES_PER_TICK = 1_000_000

TEST_ORDER = ("mlfq1", "mlfqRR", "mlfqBoost")
TEST_TITLES = {
    "mlfq1": "mlfq1: Short Job Preemption vs Long Job",
    "mlfqRR": "mlfqRR: Same-Priority Round-Robin & FIFO",
    "mlfqBoost": "mlfqBoost: Priority Boost Anti-Starvation",
}

PATTERN = re.compile(
    r"test=(\S+)\s+label=(\S+)\s+pid=(\d+)\s+"
    r"arrival=(-?\d+)\s+first_run=(-?\d+)\s+duration=(-?\d+)\s+"
    r"completion=(-?\d+)\s+context_switches=(-?\d+)"
)


def read_xv6_file(img_path, target_name):
    """Extract target_name from the root directory of an xv6 fs.img."""
    with open(img_path, "rb") as f:
        img = f.read()

    def raw_block(blk):
        start = blk * BSIZE
        return img[start : start + BSIZE]

    sb = struct.unpack_from("<8I", raw_block(1), 0)
    magic, _, _, ninodes, _, logstart, inodestart, _ = sb
    if magic != FSMAGIC:
        return None

    log_hdr = raw_block(logstart)
    log_n = struct.unpack_from("<i", log_hdr, 0)[0]
    log_map = {}
    if 0 < log_n <= LOGBLOCKS:
        dst_blocks = struct.unpack_from(f"<{log_n}i", log_hdr, 4)
        for i, dst in enumerate(dst_blocks):
            log_map[dst] = logstart + 1 + i

    def read_block(blk):
        return raw_block(log_map.get(blk, blk))

    def read_inode(inum):
        if inum <= 0 or inum >= ninodes:
            return None
        blk = inodestart + (inum // (BSIZE // 64))
        off = (inum % (BSIZE // 64)) * 64
        fields = struct.unpack_from("<4h14I", read_block(blk), off)
        return fields[0], fields[4], list(fields[5:])

    def read_inode_data(size, addrs):
        chunks = []
        remaining = size
        for blk in addrs[:NDIRECT]:
            if remaining <= 0 or blk == 0:
                break
            take = min(BSIZE, remaining)
            chunks.append(read_block(blk)[:take])
            remaining -= take
        if remaining > 0 and addrs[NDIRECT] != 0:
            ind = struct.unpack_from(f"<{BSIZE // 4}I", read_block(addrs[NDIRECT]), 0)
            for blk in ind:
                if remaining <= 0 or blk == 0:
                    break
                take = min(BSIZE, remaining)
                chunks.append(read_block(blk)[:take])
                remaining -= take
        return b"".join(chunks)

    root = read_inode(ROOTINO)
    if not root:
        return None
    _, root_size, root_addrs = root
    root_data = read_inode_data(root_size, root_addrs)

    for off in range(0, len(root_data), 16):
        inum, raw_name = struct.unpack_from(f"<H{DIRSIZ}s", root_data, off)
        if inum == 0:
            continue
        name = raw_name.split(b"\x00", 1)[0].decode("ascii", errors="replace")
        if name == target_name:
            node = read_inode(inum)
            if not node:
                return None
            return read_inode_data(node[1], node[2]).decode("utf-8", errors="replace")
    return None


def parse_mlfq_runs(text):
    """Parse MLFQ records and keep the latest run for each test."""
    latest = {}
    cur_test = None
    cur_rows = []
    seen_labels = set()

    def flush():
        if cur_test and cur_rows:
            latest[cur_test] = list(cur_rows)

    for line in text.splitlines():
        m = PATTERN.search(line)
        if not m:
            continue
        test_name, label = m.group(1), m.group(2)
        if test_name not in TEST_TITLES:
            continue
        row = {
            "label": label,
            "pid": int(m.group(3)),
            "arrival": int(m.group(4)),
            "first_run": int(m.group(5)),
            "duration": int(m.group(6)),
            "completion": int(m.group(7)),
            "switches": int(m.group(8)),
        }
        if test_name != cur_test or label in seen_labels:
            flush()
            cur_test = test_name
            cur_rows = []
            seen_labels = set()
        cur_rows.append(row)
        seen_labels.add(label)

    flush()
    return latest


def check_test(test_name, rows):
    by_label = {r["label"]: r for r in rows}
    failures = []

    if test_name == "mlfq1":
        long_job = by_label.get("long_job")
        short = by_label.get("short_job")
        if not long_job or not short:
            return ["missing long_job or short_job record"]
        resp = short["first_run"] - short["arrival"]
        if resp < 0 or resp >= 3 * CYCLES_PER_TICK:
            failures.append(f"short_job response too slow ({resp})")
        if short["completion"] >= long_job["completion"]:
            failures.append("short_job did not finish before long_job")
        if short["duration"] >= long_job["duration"]:
            failures.append("short_job duration >= long_job duration")

    elif test_name == "mlfqRR":
        rr = [by_label.get(f"rr_{i}") for i in range(3)]
        if any(r is None for r in rr):
            return ["missing rr_0..rr_2 records"]
        if not (rr[0]["first_run"] <= rr[1]["first_run"] <= rr[2]["first_run"]):
            failures.append("initial dispatch broke FIFO order")
        if rr[1]["first_run"] >= rr[0]["completion"] or rr[2]["first_run"] >= rr[1]["completion"]:
            failures.append("children ran serially instead of round-robin")
        if rr[1]["first_run"] - rr[0]["first_run"] >= 9 * CYCLES_PER_TICK:
            failures.append("rr_1 delayed too long before first run")
        for r in rr:
            if r["switches"] < 6:
                failures.append(f"{r['label']} had only {r['switches']} switches")

    elif test_name == "mlfqBoost":
        hog = by_label.get("starved_hog")
        blockers = [r for r in rows if r["label"].startswith("blocker_")]
        if not hog or not blockers:
            return ["missing starved_hog or blocker records"]
        last_blocker = blockers[-1]
        if hog["completion"] >= last_blocker["completion"]:
            failures.append(
                f"starved_hog completed after {last_blocker['label']} "
                f"({hog['completion']} >= {last_blocker['completion']})"
            )

    return failures


def print_test_report(test_name, rows):
    print(f"\n=== {TEST_TITLES[test_name]} ===")
    print(
        f"{'Label':<12} {'PID':>4} {'Arrival':>11} {'FirstRun':>11} "
        f"{'Completion':>11} {'Runtime':>10} {'Response':>9} "
        f"{'Turnaround':>11} {'Waiting':>10} {'Switches':>8} {'Run%':>6}"
    )

    tot_rt = tot_resp = tot_tat = tot_wait = tot_sw = 0
    tot_pct = 0.0
    for r in rows:
        resp = r["first_run"] - r["arrival"]
        tat = r["completion"] - r["arrival"]
        wait = tat - r["duration"]
        run_pct = 100.0 * r["duration"] / tat if tat else 0.0
        tot_rt += r["duration"]
        tot_resp += resp
        tot_tat += tat
        tot_wait += wait
        tot_sw += r["switches"]
        tot_pct += run_pct
        print(
            f"{r['label']:<12} {r['pid']:>4} {r['arrival']:>11} "
            f"{r['first_run']:>11} {r['completion']:>11} {r['duration']:>10} "
            f"{resp:>9} {tat:>11} {wait:>10} {r['switches']:>8} {run_pct:>5.1f}%"
        )

    n = len(rows)
    print(
        f"{'Average':<12} {'-':>4} {'-':>11} {'-':>11} {'-':>11} "
        f"{tot_rt // n:>10} {tot_resp // n:>9} {tot_tat // n:>11} "
        f"{tot_wait // n:>10} {tot_sw / n:>8.1f} {tot_pct / n:>5.1f}%"
    )

    failures = check_test(test_name, rows)
    if failures:
        print(f"Status: FAIL ({'; '.join(failures)})")
        return False
    print("Status: PASS")
    return True


def load_log_source(cli_path):
    if cli_path:
        with open(cli_path, encoding="utf-8", errors="replace") as f:
            return cli_path, f.read()

    img_text = read_xv6_file("fs.img", "logfile.txt") if os.path.exists("fs.img") else None
    img_runs = parse_mlfq_runs(img_text) if img_text else {}

    host_text = None
    host_runs = {}
    if os.path.exists("logfile.txt"):
        with open("logfile.txt", encoding="utf-8", errors="replace") as f:
            host_text = f.read()
        host_runs = parse_mlfq_runs(host_text)

    if img_runs and host_runs:
        if os.path.getmtime("logfile.txt") > os.path.getmtime("fs.img"):
            return "logfile.txt", host_text
        return "fs.img:logfile.txt", img_text
    if img_runs:
        return "fs.img:logfile.txt", img_text
    if host_runs:
        return "logfile.txt", host_text
    return None, None


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print("Usage: python3 stats.py [logfile.txt]")
        print("Reads MLFQ stats from fs.img:logfile.txt or a host logfile.")
        sys.exit(0)

    cli_path = sys.argv[1] if len(sys.argv) > 1 else None
    source, text = load_log_source(cli_path)
    if not text:
        print(
            "No MLFQ records found in fs.img or logfile.txt.\n"
            "Run mlfq1, mlfqRR, and/or mlfqBoost inside `make qemu` first.",
            file=sys.stderr,
        )
        sys.exit(1)

    runs = parse_mlfq_runs(text)
    if not runs:
        print(
            f"No MLFQ records found in {source}.\n"
            "Run mlfq1, mlfqRR, and/or mlfqBoost inside `make qemu` first.",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"Source: {source}")
    passed = 0
    failed = 0
    missing = []
    for name in TEST_ORDER:
        if name not in runs:
            missing.append(name)
            continue
        if print_test_report(name, runs[name]):
            passed += 1
        else:
            failed += 1

    print(f"\nSummary: {passed + failed}/3 tests recorded, {passed} passed, {failed} failed")
    if missing:
        print(f"Not yet recorded: {', '.join(missing)}")

    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
