"""Plot Chapter 06 estimates and draw the free-body diagram for the worked frame."""

from argparse import ArgumentParser
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
JOINTS = ["Hip", "Knee", "Ankle"]
CONDITIONS = {
    "barbell_only": ("20 kg · barbell only", "#0A6478", "-"),
    "barbell_plus_plates": ("50 kg · barbell plus plates", "#BA4B26", "--"),
}
INK = "#182D3C"
SLATE = "#4C6170"


def plot_axis(ax, frames, curves, joint, metric, label):
    for condition, (_, color, style) in CONDITIONS.items():
        trials = frames[frames["condition"].eq(condition)]
        for _, rep in trials.groupby("repetition"):
            ax.plot(rep["cycle_pct"], rep[f"{joint}_{metric}"], c=color, alpha=0.28, lw=0.75)
        band = curves[curves["condition"].eq(condition) & curves["joint"].eq(joint)
                      & curves["measure"].eq(metric)]
        ax.fill_between(band["cycle_pct"], band["q25"], band["q75"],
                        color=color, alpha=0.14, lw=0)
        ax.plot(band["cycle_pct"], band["median"], c=color, lw=2.25, ls=style)
    ax.axvline(curves["cycle_pct"].min(), lw=0.65, ls=":", c="#97A6AC", zorder=0)
    ax.axvline(curves["cycle_pct"].max(), lw=0.65, ls=":", c="#97A6AC", zorder=0)
    if metric in {"fx_N", "moment_Nm"}:
        ax.axhline(0, lw=0.7, c="#9AA8AF", zorder=0)
    ax.set(xlim=(17, 83), xticks=np.arange(20, 81, 10), ylabel=label)
    ax.grid(axis="y", c="#E4EBEF", lw=0.65)
    ax.set_axisbelow(True)
    ax.spines[["right", "top"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#BBC8CF")
    ax.tick_params(length=2.5, color="#BBC8CF")


def save_curves(frames, curves, path, *, moments=False):
    metrics = [("moment_Nm", "M (N·m)")] if moments else [("fx_N", "$R_x$ (N)"), ("fy_N", "$R_y$ (N)")]
    ncols = len(metrics)
    fig, axs = plt.subplots(3, ncols, squeeze=False, sharex="col",
                            figsize=(7.42, 6.38 if moments else 7.35), layout="constrained")
    for row, joint in enumerate(JOINTS):
        for col, (metric, units) in enumerate(metrics):
            ax = axs[row, col]
            plot_axis(ax, frames, curves, joint.lower(), metric, f"{joint}\n{units}")
            if row == 2:
                ax.set_xlabel("Original repetition window (%)", labelpad=6)
    if not moments:
        axs[0, 0].set_title("Horizontal reaction", loc="left", color=INK, pad=8, fontsize=11)
        axs[0, 1].set_title("Vertical reaction", loc="left", color=INK, pad=8, fontsize=11)
    fig.legend(
        handles=[Line2D([], [], c=c, ls=s, lw=2.2, label=l) for l, c, s in CONDITIONS.values()],
        loc="outside upper center", frameon=False, ncols=2, columnspacing=2.3, handlelength=2.7,
    )
    fig.savefig(path, dpi=205, facecolor="white")
    plt.close(fig)


def save_example(frames, worked, path):
    row = worked.iloc[0]
    frame = frames[frames["condition"].eq("barbell_plus_plates")
                   & frames["frame_index"].eq(row["frame_index"])].iloc[0]

    def point(name):
        return np.array([frame[f"{name}_x_m"], frame[f"{name}_y_m"]])

    ankle, knee, hip = (point(joint.lower()) for joint in JOINTS[::-1])
    hat, thigh, bar = (point(name) for name in ["hat_com", "thigh_pair_com", "bar_com"])
    shoulder = hip + (hat - hip) / 0.626
    ankle, hip, shoulder, hat, thigh, bar = [
        p - knee for p in (ankle, hip, shoulder, hat, thigh, bar)
    ]
    knee = np.zeros(2)
    fig, ax = plt.subplots(figsize=(4.3, 4.1))
    fig.subplots_adjust(left=0.025, right=0.99, top=0.96, bottom=0.04)
    ax.plot(*np.column_stack([0.43 * ankle, knee]), color="#C9D4DB", lw=4, solid_capstyle="round")
    ax.plot(*np.column_stack([knee, hip, shoulder]), color=INK, lw=4, solid_capstyle="round")
    ax.scatter(*np.column_stack([knee, hip, shoulder]), s=26, c=INK, zorder=3)
    ax.scatter(*bar, s=77, c="#BA4B26", zorder=3)
    ax.scatter(*np.column_stack([hat, thigh]), s=34, c="#BA4B26", zorder=3)
    for p, label, offset in [(hip, "H", (6, -1)), (shoulder, "S", (-20, -5)),
                             (knee, "K", (-18, 0)), (bar, "B", (-15, 3))]:
        ax.annotate(label, p, xytext=offset, textcoords="offset points", color=INK, weight="bold")
    for p, text, offset in [(bar, "Bar weight", (-44, -4)),
                             (hat, "HAT weight", (-44, -4)),
                             (thigh, "Thigh weight", (10, -1))]:
        tail = p + [0, -0.11]
        ax.annotate("", tail, p, arrowprops={"arrowstyle": "-|>", "lw": 1.5, "color": "#BA4B26"})
        ax.annotate(text, tail, xytext=offset, textcoords="offset points", color="#9B3E21", fontsize=8)
    ax.annotate("", [0, 0.22], knee,
                arrowprops={"arrowstyle": "-|>", "lw": 2.0, "color": "#0A6478", "shrinkA": 0})
    ax.text(0.017, 0.207, "$R_K$", c="#0A6478", weight="bold", fontsize=12)
    # Curved counterclockwise arrow on the proximal side of the knee cut.
    ax.add_patch(FancyArrowPatch((0.033, -0.074), (0.104, 0.009),
                                 connectionstyle="arc3,rad=0.45", arrowstyle="-|>",
                                 mutation_scale=12, lw=1.65, color="#0A6478"))
    ax.text(0.112, -0.045, "$M_K$", c="#0A6478", weight="bold", fontsize=11)
    axis_origin = (-0.14, -0.18)
    for dp, label in [((0.09, 0), "+X"), ((0, 0.09), "+Y")]:
        end = np.add(axis_origin, dp)
        ax.annotate("", end, axis_origin, arrowprops={"arrowstyle": "->", "color": SLATE, "lw": 1})
        ax.text(end[0] + 0.009, end[1], label, c=SLATE, fontsize=8)
    ax.set(xlim=(-0.17, 0.46), ylim=(-0.21, 0.61), aspect="equal")
    ax.axis("off")
    fig.savefig(path, dpi=220, facecolor="white")
    plt.close(fig)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    matplotlib.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9.5, "axes.labelcolor": INK,
        "xtick.color": SLATE, "ytick.color": SLATE, "axes.unicode_minus": True,
    })
    frames = pd.read_csv(args.results / "06_Frame_Kinetics.csv")
    curves = pd.read_csv(args.results / "06_Condition_Curves.csv")
    worked = pd.read_csv(args.results / "06_Worked_Example.csv")
    valid = frames[frames["use_for_peaks"]]
    save_curves(valid, curves, args.results / "06_Joint_Reaction_Curves.png")
    save_curves(valid, curves, args.results / "06_Net_Moment_Curves.png", moments=True)
    save_example(valid, worked, args.results / "06_Knee_Free_Body.png")


if __name__ == "__main__":
    main()
