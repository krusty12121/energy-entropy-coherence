"""Regenerate the simulated figures and data: python reproduce.py

Writes figures/*.png and data/*.csv, and prints the paper's check values.
"""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from flowmodel import calibration as cal
from flowmodel import classroom as room
from flowmodel import coherence as co
from flowmodel import schoolday as day

ROOT = Path(__file__).resolve().parent
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"

plt.rcParams.update({
    "font.size": 9, "text.color": INK, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": AXIS,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID,
    "axes.axisbelow": True, "ytick.left": False, "lines.linewidth": 2,
    "legend.frameon": False,
})


def new_figure(title, subtitle):
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=160)
    fig.subplots_adjust(top=0.78, left=0.09, right=0.85, bottom=0.13)
    fig.text(0.09, 0.94, title, fontsize=12, fontweight="bold")
    fig.text(0.09, 0.895, subtitle, color=MUTED)
    return fig, ax


def save(fig, name):
    fig.savefig(ROOT / "figures" / name)
    plt.close(fig)


def write_csv(name, header, rows):
    with open(ROOT / "data" / name, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def figure_4():
    styles = {
        "Good fit": (AXIS, "--"), "No review": (INK, ":"),
        "Early short review": (BLUE, "-"), "Late short review": (AQUA, "--"),
        "Late long review": (ORANGE, "-."),
    }
    fig, ax = new_figure(
        "Early review keeps synchrony; after losing track, more is needed",
        "Coherence C over a 50-minute lesson; illustrative parameters, not measured",
    )
    ax.axvspan(8, 16, color="#efefef", lw=0)
    ax.text(12, 1.02, "Difficult passage", ha="center", color=MUTED)
    ax.axhline(0.5, color=MUTED, lw=1, ls=(0, (4, 3)))
    ax.text(50, 0.52, "Threshold θ", ha="right", color=MUTED)
    runs = {}
    for name, (lesson, review) in co.SCENARIOS.items():
        times, runs[name] = co.simulate(lesson, review)
        color, ls = styles[name]
        ax.plot(times, runs[name], color=color, ls=ls, label=name)
    ax.set(xlim=(0, 50), ylim=(0, 1.08), xlabel="Minutes", yticks=[0, 0.25, 0.5, 0.75, 1])
    fig.legend(loc="upper left", bbox_to_anchor=(0.08, 0.885), ncols=5, fontsize=8,
               handlelength=2.6, columnspacing=1.4)
    save(fig, "figure_4_hysteresis.png")
    write_csv("figure_4.csv", ["minute", *runs],
              [[t, *(f"{v[i]:.4f}" for v in runs.values())] for i, t in enumerate(times)])


def bifurcation():
    low, high = co.bistable_range()
    fig, ax = new_figure(
        "Between the folds, keeping up and falling behind are both stable",
        "Steady states of the coherence equation (γ = 0.25, α = 2, θ = 0.5)",
    )
    ax.axvspan(low, high, color="#efefef", lw=0)
    ax.text((low + high) / 2, 1.03, f"Bistable: {low:.3f}–{high:.3f}", ha="center", color=MUTED)
    branches = {"keeping up": [], "falling behind": [], "unstable": []}
    for i in range(1001):
        m = i / 1000
        for c, stable in co.fixed_points(m, n=401):
            key = "unstable" if not stable else "keeping up" if c > 0.5 else "falling behind"
            branches[key].append((m, c))
    for key, ls, color in (("keeping up", "-", BLUE), ("falling behind", "-", BLUE),
                           ("unstable", "--", MUTED)):
        ax.plot(*zip(*branches[key]), ls=ls, color=color)
    ax.text(0.02, 0.90, "Keeping up (stable)")
    ax.text(0.98, 0.09, "Falling behind (stable)", ha="right")
    ax.annotate("Unstable: the real\ntipping point", (0.46, 0.46), (0.17, 0.42),
                arrowprops=dict(arrowstyle="-", color=AXIS))
    ax.plot([0.55, 0.55], [0, 1], color=AXIS, lw=1)
    ax.annotate("Lesson after minute 16\n(mismatch 0.55)", (0.55, 0.33), (0.68, 0.30),
                color=MUTED, arrowprops=dict(arrowstyle="-", color=AXIS))
    ax.set(xlim=(0, 1), ylim=(0, 1.08), xlabel="Mismatch", ylabel="Coherence C")
    save(fig, "bifurcation.png")


def classroom():
    sensitivities = room.class_sensitivities()
    finals = {name: [room.final_coherence(s, name) for s in sensitivities]
              for name in room.CLASS_SCENARIOS}
    fig, axes = plt.subplots(4, 1, figsize=(8, 5.4), dpi=160, sharex=True, sharey=True)
    fig.subplots_adjust(top=0.84, left=0.25, right=0.85, bottom=0.11, hspace=0.35)
    fig.text(0.04, 0.95, "The class splits in two; an early review keeps more students",
             fontsize=12, fontweight="bold")
    fig.text(0.04, 0.91, "Simulated students by coherence at the end of the lesson; "
             "assumed sensitivity 1.0 ± 0.2 (SD), not measured", color=MUTED)
    bins = [i / 25 for i in range(26)]
    for ax, (name, values) in zip(axes, finals.items()):
        weights = [100 / len(values)] * len(values)
        ax.hist(values, bins=bins, weights=weights, color=BLUE, rwidth=0.85)
        ax.axvline(0.5, color=MUTED, lw=1, ls=(0, (4, 3)))
        ax.text(-0.09, 0.5, name, ha="right", va="center", transform=ax.transAxes)
        ax.text(1.02, 0.5, f"{room.share_keeping_up(values):.0%} keep up", va="center",
                transform=ax.transAxes)
        ax.yaxis.set_major_formatter("{x:.0f}%")
    axes[0].text(0.49, 1.06, "Threshold θ", ha="center", color=MUTED,
                 transform=axes[0].get_xaxis_transform())
    axes[-1].set(xlim=(0, 1), xlabel="Coherence C at minute 50 (bars: % of class)")
    save(fig, "classroom.png")
    write_csv("classroom.csv", ["sensitivity", *finals],
              [[f"{s:.4f}", *(f"{v[i]:.4f}" for v in finals.values())]
               for i, s in enumerate(sensitivities)])


def school_day():
    runs = {fit: day.simulate_day(fit, day.FITTED) for fit in (True, False)}

    fig, ax = new_figure(
        "6 hours later: ~2% of resources left under poor fit, ~25% under good fit",
        "Available cognitive resources (%); 50-minute lessons, 10-minute breaks; illustrative",
    )
    for h in range(6):
        ax.axvspan(h + 5 / 6, h + 1, color="#efefef", lw=0)
    hours = [t / 60 for t in range(361)]
    for fit, color, label in ((True, AXIS, "Good fit"), (False, BLUE, "Poor fit")):
        resources = runs[fit][0]
        ax.plot(hours, resources, color=color)
        ax.text(6.07, resources[-1], f"{label} {resources[-1]:.1f}%", va="center")
    ax.set(xlim=(0, 6), ylim=(0, 104), xlabel="Hours")
    save(fig, "figure_S1_school_day.png")

    fig, ax = new_figure(
        "Poor fit falls below threshold by minute 13; good fit stays above 0.8",
        "Effective concentration in the first lesson (available resources × attention); illustrative",
    )
    ax.axhline(day.FOCUS_THRESHOLD, color=MUTED, lw=1, ls=(0, (4, 3)))
    ax.text(49, 0.52, "Focus threshold", ha="right", color=MUTED)
    for fit, color, label in ((True, AXIS, "Good fit"), (False, BLUE, "Poor fit")):
        first = runs[fit][1][:50]
        ax.plot(range(50), first, color=color)
        ax.text(49.6, first[-1], label, va="center")
    lost = day.focus_lost_at(runs[False][1])
    ax.plot(lost, runs[False][1][lost], "o", ms=8, mfc="white", mec=BLUE, mew=2)
    ax.text(lost + 1, runs[False][1][lost], f"Below threshold at minute {lost}", va="center")
    ax.set(xlim=(0, 49), ylim=(0, 1.04), xlabel="Minutes")
    save(fig, "figure_S2_first_lesson.png")

    write_csv("figure_S1.csv", ["minute", "good_fit", "poor_fit"],
              [[t, f"{runs[True][0][t]:.3f}", f"{runs[False][0][t]:.3f}"] for t in range(361)])


def print_checks():
    print("Commute, 30 min at 4 persons/m2:",
          f"s=1.0 -> {30 * cal.crowding_multiplier(4):.1f} min,",
          f"s=1.3 -> {30 * cal.crowding_multiplier(4, 1.3):.1f} min")
    print(f"lambda = {cal.learning_rate():.3f} per exposure")
    print("Bistable mismatch range: {:.3f} to {:.3f}".format(*co.bistable_range()))
    for label, params in (("printed", day.PRINTED), ("fitted", day.FITTED)):
        for fit in (True, False):
            resources, conc = day.simulate_day(fit, params)
            print(f"School day, {label} parameters, {'good' if fit else 'poor'} fit:",
                  f"{resources[-1]:.2f}% left, focus lost at minute {day.focus_lost_at(conc)}")
    print("Shortest review that restores synchrony (minutes):")
    for start in (11, 14, 16, 20, 25):
        cells = (f"mismatch {m}: {co.minimum_review(start, m)}" for m in (0.3, 0.1))
        print(f"  starting at minute {start}: " + ", ".join(cells))

    print("Highest sensitivity that still keeps up:")
    for name in room.CLASS_SCENARIOS:
        print(f"  {name}: {room.critical_sensitivity(name):.2f}")


def main():
    for folder in ("figures", "data"):
        (ROOT / folder).mkdir(exist_ok=True)
    figure_4()
    bifurcation()
    classroom()
    school_day()
    print_checks()


if __name__ == "__main__":
    main()
