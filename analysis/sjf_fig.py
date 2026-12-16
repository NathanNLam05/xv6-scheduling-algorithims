import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

out = sys.argv[1]
ticks = 10000.0
runs = {
    1: (4021847, 10680613),
    2: (161383, 720778),
    3: (1241944, 4019000),
    4: (16100, 159921),
    5: (722045, 1239780),
}
lengths = {1: 200, 2: 20, 3: 100, 4: 5, 5: 20}
colors = {1: "#2f6f9f", 2: "#d9822b", 3: "#4f9a5a", 4: "#b8485a", 5: "#7d63b0"}

sjf = {j: (s / ticks, f / ticks) for j, (s, f) in runs.items()}
dur = {j: f - s for j, (s, f) in sjf.items()}
fifo = {}
t = 0.0
for j in [1, 2, 3, 4, 5]:
    fifo[j] = (t, t + dur[j])
    t += dur[j]

avg_sjf = sum(f for _, f in sjf.values()) / 5
avg_fifo = sum(f for _, f in fifo.values()) / 5

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13})
fig, ax = plt.subplots(figsize=(13.33, 5.6), dpi=200)
rows = [("FIFO\n(arrival order)", fifo, 1.0), ("SJF\n(shortest first)", sjf, 0.0)]
for label, sched, y in rows:
    for j, (s, f) in sched.items():
        ax.barh(y, f - s, left=s, height=0.62, color=colors[j], edgecolor="white", linewidth=2)
        w = f - s
        if w > 110:
            ax.text(s + w / 2, y, f"Job {j}", ha="center", va="center", color="white", fontsize=13, fontweight="bold")
        elif w > 25:
            ax.text(s + w / 2, y, f"{j}", ha="center", va="center", color="white", fontsize=14, fontweight="bold")
        else:
            ax.text(s + w / 2, y + 0.42, f"{j}", ha="center", va="bottom", color=colors[j], fontsize=12, fontweight="bold")
    avg = avg_fifo if y == 1.0 else avg_sjf
    ax.text(1095, y, f"avg turnaround\n{avg:,.0f} ms", ha="left", va="center", fontsize=13,
            color="#222", fontweight="bold" if y == 0.0 else "normal")

ax.set_yticks([1.0, 0.0])
ax.set_yticklabels([r[0] for r in rows], fontsize=14)
ax.set_xlim(0, 1260)
ax.set_ylim(-0.6, 1.75)
ax.set_xlabel("Time since jobs arrived (ms)", fontsize=13)
for s in ["top", "right", "left"]:
    ax.spines[s].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", color="#e5e5e5", zorder=0)
ax.set_axisbelow(True)

legend = "   ".join(f"Job {j}: {lengths[j]}M" for j in [1, 2, 3, 4, 5])
ax.set_title("Shortest Job First: same five jobs, run shortest first", fontsize=20, fontweight="bold", loc="left", pad=34)
ax.text(0, 1.93, "Declared lengths (loop iterations)   " + legend, transform=ax.get_yaxis_transform(),
        fontsize=12, color="#555", ha="left")
fig.text(0.01, 0.01, "SJF row: measured sjftest run in xv6 (1 CPU). FIFO row: the same measured run times placed in arrival order.",
         fontsize=10, color="#777")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(out, facecolor="white")
print(out, round(avg_sjf, 1), round(avg_fifo, 1))
