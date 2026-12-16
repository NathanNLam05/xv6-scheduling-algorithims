import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

out = sys.argv[1]
w = {1: 3.2, 2: 1.0, 3: 2.1, 4: 0.5, 5: 1.0}
col = {1: "#2f6f9f", 2: "#d9822b", 3: "#4f9a5a", 4: "#b8485a", 5: "#7d63b0"}
gap, h = 0.22, 0.9

fig, ax = plt.subplots(figsize=(10, 4.2), dpi=250)
ax.set_xlim(0, 12)
ax.set_ylim(0, 5)
ax.axis("off")

def block(x, y, width, c, alpha=1.0):
    ax.add_patch(FancyBboxPatch((x, y), width, h, boxstyle="round,pad=0,rounding_size=0.14",
                                facecolor=c, edgecolor="none", alpha=alpha))

x = 0.6
top_y = 3.4
for j in [1, 2, 3, 4, 5]:
    block(x, top_y, w[j], col[j], 0.35)
    x += w[j] + gap
top_end = x - gap

order = [1, 3, 5, 2, 4]
total = sum(w[j] for j in order) + gap * (len(order) - 1)
cpu_x = 9.6
x = cpu_x - 0.7 - total
bot_y = 0.8
for j in order:
    block(x, bot_y, w[j], col[j])
    x += w[j] + gap

ax.add_patch(FancyArrowPatch(((0.6 + top_end) / 2, top_y - 0.15), ((0.6 + top_end) / 2, bot_y + h + 0.2),
                             arrowstyle="-|>", mutation_scale=22, color="#9a9a9a", lw=2.2))
ax.add_patch(FancyArrowPatch((cpu_x - 0.55, bot_y + h / 2), (cpu_x - 0.05, bot_y + h / 2),
                             arrowstyle="-|>", mutation_scale=22, color="#333", lw=2.2))

ax.add_patch(FancyBboxPatch((cpu_x, bot_y - 0.35), 1.6, h + 0.7, boxstyle="round,pad=0,rounding_size=0.22",
                            facecolor="white", edgecolor="#333", lw=2.6))
for i in range(4):
    yy = bot_y - 0.2 + i * 0.4
    ax.plot([cpu_x - 0.18, cpu_x], [yy, yy], color="#333", lw=2.2, solid_capstyle="round")
    ax.plot([cpu_x + 1.6, cpu_x + 1.78], [yy, yy], color="#333", lw=2.2, solid_capstyle="round")
ax.text(cpu_x + 0.8, bot_y + h / 2, "CPU", ha="center", va="center", fontsize=22, fontweight="bold",
        color="#333", family="DejaVu Sans")

fig.savefig(out, facecolor="white", bbox_inches="tight", pad_inches=0.15)
