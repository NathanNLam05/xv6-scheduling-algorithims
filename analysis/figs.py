import csv, sys, os, statistics as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

src, out = sys.argv[1], sys.argv[2]
R = list(csv.DictReader(open(src)))
for x in R:
    for k in ("run", "job", "switches"):
        x[k] = int(x[k])
    for k in ("turnaround", "response", "waiting", "duration"):
        x[k] = float(x[k])

A = ["RR", "SJF", "FIFO", "LOTTERY", "CFS", "MLFQ"]
NAME = {"RR": "RR", "SJF": "SJF", "FIFO": "FIFO", "LOTTERY": "Lottery", "CFS": "CFS", "MLFQ": "MLFQ"}
COL = {"RR": "#2f6f9f", "SJF": "#b8485a", "FIFO": "#d9822b", "LOTTERY": "#4f9a5a", "CFS": "#7d63b0", "MLFQ": "#8a8a8a"}
tests = []
for x in R:
    if x["test"] not in tests:
        tests.append(x["test"])

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 17,
                     "axes.titlelocation": "left"})
RUNS = sorted({x["run"] for x in R})
NOTE = f"Mean of {len(RUNS)} runs in xv6 (QEMU, 1 CPU); error bars show the range across runs."


def sel(t, a, jobs=None, run=None):
    return [x for x in R if x["test"] == t and x["algo"] == a
            and (jobs is None or x["job"] in jobs) and (run is None or x["run"] == run)]


def per_run(t, a, f, jobs=None):
    return [st.mean(x[f] for x in sel(t, a, jobs, r)) for r in RUNS]


def save(fig, name, note=NOTE):
    fig.text(0.01, 0.01, note, fontsize=10, color="#777")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(out, name), dpi=200, facecolor="white")
    plt.close(fig)


# 1. Heatmap
M = np.array([[st.mean(per_run(t, a, "turnaround")) for a in A] for t in tests])
rel = M / M.min(axis=1, keepdims=True)
fig, ax = plt.subplots(figsize=(11, 8.4))
im = ax.imshow(np.minimum(rel, 4), cmap="YlOrRd", vmin=1, vmax=4, aspect="auto")
for i in range(len(tests)):
    for j in range(len(A)):
        v = rel[i, j]
        ax.text(j, i, "best" if v == 1 else f"{v:.1f}×", ha="center", va="center", fontsize=12,
                color="white" if v > 2.6 else "#222", fontweight="bold" if v == 1 else "normal")
ax.set_xticks(range(len(A)), [NAME[a] for a in A])
ax.set_yticks(range(len(tests)), [t.replace("_", " ") for t in tests])
ax.xaxis.tick_top()
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.set_title("No scheduler wins every workload", pad=70)
ax.text(0, 1.085, "Average turnaround relative to the best scheduler for each scenario (lower is better)",
        transform=ax.transAxes, fontsize=12, color="#555")
cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02, ticks=[1, 2, 3, 4])
cb.ax.set_yticklabels(["1×", "2×", "3×", "4×+"])
cb.outline.set_visible(False)
save(fig, "graph1_turnaround_heatmap.png", f"Mean of {len(RUNS)} runs in xv6 (QEMU, 1 CPU), all 12 schedbench scenarios.")

# 2. Response vs turnaround (mixed)
fig, ax = plt.subplots(figsize=(11, 7))
for a in A:
    tr, rs = per_run("mixed", a, "turnaround"), per_run("mixed", a, "response")
    x, y = st.mean(rs), st.mean(tr)
    ax.errorbar(x, y, xerr=[[x - min(rs)], [max(rs) - x]], yerr=[[y - min(tr)], [max(tr) - y]],
                fmt="o", ms=14, color=COL[a], ecolor=COL[a], elinewidth=1.6, capsize=4, alpha=0.95)
    ax.annotate(NAME[a], (x, y), xytext=(12, 8), textcoords="offset points", fontsize=14,
                fontweight="bold", color=COL[a])
ax.set_xlabel("Average response time (ms)  →  slower to start")
ax.set_ylabel("Average turnaround time (ms)  →  slower to finish")
ax.set_xlim(left=0)
ax.set_ylim(bottom=0)
ax.grid(color="#eee")
ax.set_title("Fast to start vs fast to finish", pad=34)
ax.text(0, 1.02, "Mixed workload: six jobs of different lengths. Bottom left is best.",
        transform=ax.transAxes, fontsize=12, color="#555")
save(fig, "graph2_response_vs_turnaround.png")

# 3. Lottery tickets
tickets = [1, 2, 10, 50, 200]
fig, ax = plt.subplots(figsize=(11, 6.6))
xs = np.arange(len(tickets))
for k, a in enumerate(["RR", "LOTTERY"]):
    vals = [per_run("ticketratios", a, "turnaround", {j}) for j in range(5)]
    mean = [st.mean(v) for v in vals]
    err = [[m - min(v) for m, v in zip(mean, vals)], [max(v) - m for m, v in zip(mean, vals)]]
    ax.bar(xs + (k - 0.5) * 0.38, mean, 0.36, yerr=err, capsize=4, color=COL[a],
           label=NAME[a] + (" (ignores tickets)" if a == "RR" else ""), error_kw={"ecolor": "#555", "lw": 1.3})
ax.set_xticks(xs, [str(t) for t in tickets])
ax.set_xlabel("Tickets held by the job (all jobs do the same work)")
ax.set_ylabel("Turnaround time (ms)")
ax.legend(frameon=False, loc="upper right", ncol=2)
ax.set_ylim(0, 1650)
ax.grid(axis="y", color="#eee")
ax.set_axisbelow(True)
ax.set_title("More tickets, sooner finish", pad=34)
ax.text(0, 1.02, "Ticket ratios scenario: five identical jobs with 1, 2, 10, 50 and 200 tickets",
        transform=ax.transAxes, fontsize=12, color="#555")
save(fig, "graph3_lottery_tickets.png")

# 4. I/O vs CPU waiting
fig, ax = plt.subplots(figsize=(11, 6.6))
xs = np.arange(len(A))
groups = [("I/O-bound jobs", {1, 3, 5}, "#2f6f9f"), ("CPU-bound jobs", {0, 2, 4}, "#c9c9c9")]
for k, (lab, jobs, c) in enumerate(groups):
    vals = [per_run("iobound", a, "waiting", jobs) for a in A]
    mean = [st.mean(v) for v in vals]
    err = [[m - min(v) for m, v in zip(mean, vals)], [max(v) - m for m, v in zip(mean, vals)]]
    ax.bar(xs + (k - 0.5) * 0.38, mean, 0.36, yerr=err, capsize=4, color=c, label=lab,
           error_kw={"ecolor": "#555", "lw": 1.3})
ax.set_xticks(xs, [NAME[a] for a in A])
ax.set_ylabel("Time spent waiting to run (ms)")
ax.legend(frameon=False, loc="upper right", ncol=2)
ax.set_ylim(0, 1650)
ax.grid(axis="y", color="#eee")
ax.set_axisbelow(True)
ax.set_title("Who waits for the CPU with mixed I/O and CPU work", pad=34)
ax.text(0, 1.02, "I/O-bound scenario: three short jobs that sleep between bursts, three long CPU-bound jobs. Waiting = runnable time.",
        transform=ax.transAxes, fontsize=11.5, color="#555")
save(fig, "graph4_io_vs_cpu_waiting.png")
print("ok")
