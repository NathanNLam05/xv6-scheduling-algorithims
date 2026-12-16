import csv, sys, os, statistics as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

src, out = sys.argv[1], sys.argv[2]
R = list(csv.DictReader(open(src)))
A = ["RR", "SJF", "FIFO", "LOTTERY", "CFS", "MLFQ"]
NAME = {"RR": "RR", "SJF": "SJF", "FIFO": "FIFO", "LOTTERY": "Lottery", "CFS": "CFS", "MLFQ": "MLFQ"}
tests = []
for x in R:
    if x["test"] not in tests:
        tests.append(x["test"])

RUNS = sorted({x["run"] for x in R})
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13})


def value(t, a, f):
    runs = []
    for r in RUNS:
        v = [float(x[f]) for x in R if x["test"] == t and x["algo"] == a and x["run"] == r]
        runs.append(sum(v) / len(v))
    return st.mean(runs)


def heat(field, title, sub, name):
    M = np.array([[value(t, a, field) for a in A] for t in tests])
    lo, hi = M.min(axis=1, keepdims=True), M.max(axis=1, keepdims=True)
    rel = (M - lo) / np.maximum(hi - lo, 1e-9)
    fig, ax = plt.subplots(figsize=(11, 8.4))
    im = ax.imshow(rel, cmap="YlOrRd", vmin=0, vmax=1, aspect="auto")
    for i in range(len(tests)):
        for j in range(len(A)):
            v = M[i, j]
            ax.text(j, i, f"{v:,.1f}" if v < 10 else f"{v:,.0f}", ha="center", va="center", fontsize=13,
                    color="white" if rel[i, j] > 0.62 else "#222",
                    fontweight="bold" if rel[i, j] == 0 else "normal")
    ax.set_xticks(range(len(A)), [NAME[a] for a in A])
    ax.set_yticks(range(len(tests)), [t.replace("_", " ") for t in tests])
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title, loc="left", fontsize=17, fontweight="bold", pad=70)
    ax.text(0, 1.085, sub, transform=ax.transAxes, fontsize=12, color="#555")
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02, ticks=[0, 1])
    cb.ax.set_yticklabels(["best\nin row", "worst\nin row"])
    cb.outline.set_visible(False)
    fig.text(0.01, 0.01, f"Mean of {len(RUNS)} runs in xv6 (QEMU, 1 CPU), all 12 schedbench scenarios. Bold = best in the row.",
             fontsize=10, color="#777")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(out, name), dpi=200, facecolor="white")
    plt.close(fig)


heat("turnaround", "Average turnaround time (ms)",
     "Arrival to completion, averaged over each scenario's jobs. Color runs from best to worst within each row.",
     "heatmap_turnaround_ms.png")
heat("response", "Average response time (ms)",
     "Arrival to first run, averaged over each scenario's jobs. Color runs from best to worst within each row.",
     "heatmap_response_ms.png")
print("ok")
