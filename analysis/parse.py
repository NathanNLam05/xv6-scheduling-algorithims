import csv, re, sys, os, glob, collections, statistics as st

d = sys.argv[1]
pat = re.compile(r"^test=(\S+) algo=(\S+) pid=(\d+) workload=(\d+) arrival=(\d+) first_run=(\d+) "
                 r"duration=(\d+) completion=(\d+) context_switches=(\d+) runnable=(\d+)")
files = sorted(glob.glob(os.path.join(d, "run*.txt")), key=lambda p: int(re.sub(r"\D", "", os.path.basename(p))))
RUNS = [int(re.sub(r"\D", "", os.path.basename(p))) for p in files]
rows = []
for r in RUNS:
    idx = collections.Counter()
    for line in open(os.path.join(d, f"run{r}.txt"), encoding="utf-8", errors="replace"):
        m = pat.match(line.strip())
        if not m:
            continue
        t, a = m.group(1), m.group(2)
        v = list(map(int, m.groups()[2:]))
        i = idx[(t, a)]
        idx[(t, a)] += 1
        pid, work, arr, fr, dur, comp, sw, run = v
        rows.append(dict(run=r, test=t, algo=a, job=i, workload=work,
                         turnaround=(comp - arr) / 1e4, response=(fr - arr) / 1e4,
                         waiting=run / 1e4, duration=dur / 1e4, switches=sw))
with open(os.path.join(d, "all_jobs.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)

algos = ["RR", "SJF", "FIFO", "LOTTERY", "CFS", "MLFQ"]
tests = []
for x in rows:
    if x["test"] not in tests:
        tests.append(x["test"])
print("rows", len(rows))
for t in tests:
    line = [t]
    for a in algos:
        per_run = []
        for r in RUNS:
            j = [x["turnaround"] for x in rows if x["test"] == t and x["algo"] == a and x["run"] == r]
            per_run.append(sum(j) / len(j))
        line.append(f"{a}={st.mean(per_run):.0f}±{(max(per_run)-min(per_run))/2:.0f}")
    print(" ".join(line))
