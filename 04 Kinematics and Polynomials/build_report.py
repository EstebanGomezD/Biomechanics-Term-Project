"""Build the Chapter 04 PDF and the presentation chart from the exported CSVs."""

import argparse
from io import BytesIO
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, MultipleLocator
import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle


ROOT = Path(__file__).resolve().parent
PAGE_W, PAGE_H = A4
MARGIN = 47
CONTENT_W = PAGE_W - 2 * MARGIN
INK = "#15293B"
MUTED = "#46596B"
BLUE = "#096F86"
ORANGE = "#A04430"
GRAY = "#606F7B"
GRID = "#E1E8EC"
PALE = "#F0F6F7"
WHITE = "#FFFFFF"

LABELS = {
    "trunk": "Trunk orientation",
    "thigh": "Thigh orientation",
    "shank": "Shank orientation",
    "hip_flexion": "Hip flexion",
    "knee_flexion": "Knee flexion",
}
ONLY, PLATES = "barra_sola", "barra_con_discos"
CONDITIONS = {ONLY: "Barbell only", PLATES: "Barbell plus plates"}
COND_COLORS = {ONLY: BLUE, PLATES: ORANGE}
PLOT_ANGLES = ("knee_flexion", "hip_flexion", "trunk", "thigh", "shank")
PLOT_LIMITS = {
    "knee_flexion": (-7, 122), "hip_flexion": (-10, 130),
    "trunk": (80, 145), "thigh": (0, 102), "shank": (80, 130),
}

FONT_ROOTS = (
    Path("/usr/share/fonts/truetype/liberation"),
    Path("/usr/share/fonts/truetype/liberation2"),
    Path("/Library/Fonts"),
    Path("C:/Windows/Fonts"),
)
FONT_PAIRS = (
    ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"),
    ("Arial.ttf", "Arial Bold.ttf"),
    ("arial.ttf", "arialbd.ttf"),
)
FONT = "Helvetica"
BOLD = "Helvetica-Bold"


def register_fonts():
    for directory in FONT_ROOTS:
        for regular, bold in FONT_PAIRS:
            if (directory / regular).is_file() and (directory / bold).is_file():
                pdfmetrics.registerFont(TTFont("Report", directory / regular))
                pdfmetrics.registerFont(TTFont("ReportBold", directory / bold))
                pdfmetrics.registerFontFamily("Report", normal="Report", bold="ReportBold")
                return "Report", "ReportBold"
    # Matplotlib ships a fallback with the mathematical glyphs used in the text.
    bundled = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    pdfmetrics.registerFont(TTFont("Report", bundled / "DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("ReportBold", bundled / "DejaVuSans-Bold.ttf"))
    pdfmetrics.registerFontFamily("Report", normal="Report", bold="ReportBold")
    return "Report", "ReportBold"


def para(canvas, top, body, x=MARGIN, width=CONTENT_W, size=10.6, leading=None, color=INK):
    style = ParagraphStyle("body", fontName=FONT, fontSize=size,
                           leading=leading or 1.32 * size, alignment=TA_LEFT,
                           textColor=colors.HexColor(color), splitLongWords=False)
    block = Paragraph(body, style)
    _, height = block.wrap(width, PAGE_H)
    block.drawOn(canvas, x, top - height)
    return top - height


def heading(canvas, top, name):
    canvas.setFillColor(colors.HexColor(INK))
    canvas.setFont(BOLD, 13)
    canvas.drawString(MARGIN, top - 13, name)
    return top - 22


def table(canvas, top, headings, rows, widths, row_height=22, highlight=None):
    content = [headings] + rows
    box = Table(content, colWidths=widths, rowHeights=[row_height] * len(content))
    commands = [
        ("FONTNAME", (0, 0), (-1, 0), BOLD),
        ("FONTNAME", (0, 1), (-1, -1), FONT),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor(INK)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(PALE)),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.35, colors.HexColor(GRID)),
    ]
    if highlight is not None:
        commands.extend([
            ("BACKGROUND", (0, highlight), (-1, highlight), colors.HexColor("#E3F2F1")),
            ("FONTNAME", (0, highlight), (-1, highlight), BOLD),
        ])
    box.setStyle(TableStyle(commands))
    _, height = box.wrapOn(canvas, CONTENT_W, PAGE_H)
    box.drawOn(canvas, MARGIN, top - height)
    return top - height


def start(canvas, title, subtitle, size=27):
    canvas.setFillColor(colors.HexColor(BLUE))
    canvas.setFont(BOLD, 9)
    canvas.drawString(MARGIN, PAGE_H - 54, "NTUST  /  BIOMECHANICS TERM PROJECT")
    canvas.setFillColor(colors.HexColor(INK))
    canvas.setFont(BOLD, size)
    canvas.drawString(MARGIN, PAGE_H - 90, title)
    para(canvas, PAGE_H - 102, subtitle, size=11.3, color=MUTED)
    return PAGE_H - 133


def finish(canvas, page):
    canvas.setStrokeColor(colors.HexColor(GRID))
    canvas.line(MARGIN, 44, PAGE_W - MARGIN, 44)
    canvas.setFillColor(colors.HexColor(MUTED))
    canvas.setFont(FONT, 8.5)
    canvas.drawString(MARGIN, 28, "04  /  Kinematics and polynomials")
    canvas.drawRightString(PAGE_W - MARGIN, 28, str(page))
    canvas.showPage()


def embedded_figure(canvas, fig, top, width=CONTENT_W, x=MARGIN, figure_file=None):
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=215, facecolor=WHITE)
    if figure_file:
        fig.savefig(figure_file, dpi=260, facecolor=WHITE)
    plt.close(fig)
    buffer.seek(0)
    img = ImageReader(buffer)
    pixels_x, pixels_y = img.getSize()
    height = width * pixels_y / pixels_x
    canvas.drawImage(img, x, top - height, width, height, mask="auto")
    return top - height


def style_axis(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.65)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", labelsize=8, colors=MUTED, length=2.5, width=0.7)


def segment_figure(filtered, reference_frame):
    sample = filtered.loc[
        filtered.condicion.eq(ONLY) & filtered.fotograma.eq(reference_frame)
    ].iloc[0]
    names = ("ankle", "knee", "hip", "shoulder")
    points = np.array([[sample[f"left_{point}_x_filtrada_px"],
                        -sample[f"left_{point}_y_filtrada_px"]] for point in names])
    points -= points[0]
    fig, ax = plt.subplots(figsize=(2.35, 2.02))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    ax.set_aspect("equal")
    ax.set_xlim(-77, 95)
    ax.set_ylim(-36, max(182, float(points[:, 1].max()) + 18))
    ax.axis("off")
    for i, color in enumerate((BLUE, "#6B5791", ORANGE)):
        origin, end = points[i:i+2]
        ax.plot([origin[0], end[0]], [origin[1], end[1]], color=color, linewidth=2.3)
        ax.annotate("", xy=origin + 0.64 * (end - origin), xytext=origin + 0.42 * (end - origin),
                    arrowprops={"arrowstyle": "->", "color": color, "lw": 1.95})
    ax.scatter(*points.T, s=18, facecolors=INK, zorder=3)
    offsets = [(11, 0), (-10, 5), (11, -2), (12, -1)]
    for i, (label, (dx, dy)) in enumerate(zip(names, offsets)):
        x, y = points[i]
        ax.text(x + dx, y + dy, label.capitalize(), va="center",
                ha="left" if dx > 0 else "right", fontsize=8.5, color=INK)
    ox, oy = -64, -20
    for end, label, offset in [
        ((ox+28, oy), "X", (4, -1)), ((ox, oy+29), "Y", (-4, 4)),
    ]:
        ax.annotate("", xy=end, xytext=(ox, oy),
                    arrowprops={"arrowstyle": "->", "color": GRAY, "lw": 0.9})
        ax.text(end[0]+offset[0], end[1]+offset[1], label, color=MUTED, fontsize=8)
    return fig


def comparison_figure(curves):
    fig, ax = plt.subplots(figsize=(7.0, 3.38))
    fig.subplots_adjust(left=0.091, right=0.978, top=0.86, bottom=0.18)
    style_axis(ax)
    grid = np.linspace(0, 100, 201)
    for condition in (ONLY, PLATES):
        raw, fitted = [], []
        part = curves.loc[curves.condicion.eq(condition)]
        color = COND_COLORS[condition]
        for _, rep in part.groupby("repeticion"):
            raw.append(np.interp(grid, rep.cycle_pct, rep.knee_flexion_prefit_deg))
            fitted.append(np.interp(grid, rep.cycle_pct, rep.knee_flexion_fit_deg))
        mean = np.mean(raw, axis=0)
        sd = np.std(raw, axis=0, ddof=1)
        ax.fill_between(grid, mean - sd, mean + sd, color=color, alpha=0.12, linewidth=0)
        ax.plot(grid, mean, color=color, linewidth=1.95, label=CONDITIONS[condition])
        ax.plot(grid, np.mean(fitted, axis=0), color=color, linewidth=1.3, linestyle="--")

    ax.set(xlim=(0, 100), ylim=(0, 122), ylabel="Knee flexion (°)", xlabel="Selected window (%)")
    ax.set_xticks(np.arange(0, 101, 20))
    ax.set_yticks(np.arange(0, 121, 20))
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), frameon=False, ncol=2,
              borderaxespad=0, handlelength=2.3, fontsize=9)
    return fig


def highlight_edges(ax, time, flags):
    boundaries = np.flatnonzero(np.diff(np.r_[False, flags, False]))
    half_step = (time[1] - time[0]) / 2
    for first, stop in zip(boundaries[::2], boundaries[1::2]):
        left = max(time[0], time[first] - half_step)
        right = min(time[-1], time[stop - 1] + half_step)
        ax.axvspan(left, right, facecolor="#DDE5E9", alpha=0.62, linewidth=0, zorder=0)


def derivative_figure(curves):
    examples = [(ONLY, 1), (PLATES, 5)]
    fig, axes = plt.subplots(3, 2, figsize=(7.0, 5.25), sharex="col", sharey="row")
    fig.subplots_adjust(left=0.13, right=0.979, top=0.93, bottom=0.093, wspace=0.19, hspace=0.23)
    data_cols = (
        ("knee_flexion_fit_deg", "θ (°)"),
        ("knee_flexion_omega_deg_s", "ω (°/s)"),
        ("knee_flexion_alpha_deg_s2", "α (°/s²)"),
    )
    for col, (condition, n) in enumerate(examples):
        rep = curves.loc[curves.condicion.eq(condition) & curves.repeticion.eq(n)]
        time = rep.time_rep_s.to_numpy()
        color = COND_COLORS[condition]
        for row, (data, label) in enumerate(data_cols):
            ax = axes[row, col]
            style_axis(ax)
            ax.axhline(0, color="#C3CDD5", linewidth=0.8)
            highlight_edges(ax, time, rep.knee_flexion_filter_edge.to_numpy(dtype=bool))
            if row == 0:
                ax.plot(time, rep.knee_flexion_prefit_deg, color=GRAY, linewidth=1.1)
                ax.set_title(f"{CONDITIONS[condition]} · Rep {n:02}", loc="left", fontsize=10, color=INK)
            if col == 0:
                ax.set_ylabel(label, fontsize=9, color=INK)
            ax.plot(time, rep[data], color=color, linewidth=1.65)
            ax.set_xlim(time[0], time[-1])
            ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
            ax.xaxis.set_major_locator(MultipleLocator(0.5))
        axes[-1, col].set_xlabel("Time from first frame (s)", fontsize=9, color=INK)
    return fig


def repetition_figure(rep, bottom, residual_range):
    fig, axes = plt.subplots(3, 2, figsize=(7.0, 5.1), sharex=True)
    fig.subplots_adjust(left=0.085, right=0.975, top=0.94, bottom=0.12, wspace=0.23, hspace=0.39)
    t = rep.time_rep_s.to_numpy()
    color = COND_COLORS[rep.condicion.iloc[0]]
    for ax, angle in zip(axes.flat, PLOT_ANGLES):
        style_axis(ax)
        highlight_edges(ax, t, rep[f"{angle}_filter_edge"].to_numpy(dtype=bool))
        ax.axvline(bottom, color="#8397A3", linestyle=(0, (2, 2)), linewidth=0.85)
        ax.plot(t, rep[f"{angle}_prefit_deg"], color=GRAY, linewidth=1.2)
        predicted = rep[f"{angle}_fit_deg"].to_numpy()
        fit_only = rep[f"{angle}_fit_only"].to_numpy(dtype=bool)
        ax.plot(t, np.where(fit_only, np.nan, predicted), color=color, linewidth=1.55)
        if fit_only.any():
            ax.plot(t, np.where(fit_only, predicted, np.nan), color=color, linestyle=":", linewidth=1.6)
        ax.set_ylim(*PLOT_LIMITS[angle])
        ax.set_title(f"{LABELS[angle]} (°)", loc="left", fontsize=9.5, color=INK)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
    ax = axes.flat[-1]
    style_axis(ax)
    highlight_edges(ax, t, rep.knee_flexion_filter_edge.to_numpy(dtype=bool))
    residual = rep.knee_flexion_fit_deg - rep.knee_flexion_prefit_deg
    hip_jump = rep.left_hip_jump_raw_gt_15_px
    ax.axhline(0, color="#C3CDD5", linewidth=0.8)
    ax.axvline(bottom, color="#8397A3", linestyle=(0, (2, 2)), linewidth=0.85)
    ax.plot(t, residual, color=color, linewidth=1.35)
    ax.scatter(t[hip_jump], residual[hip_jump], color=color, s=12, zorder=5)
    ax.set_ylim(-residual_range, residual_range)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
    ax.set_title("Knee fit minus pre-fit (°)", loc="left", fontsize=9.5, color=INK)
    for ax in axes[-1]:
        ax.set_xlim(t[0], t[-1])
        ax.xaxis.set_major_locator(MultipleLocator(0.5))
        ax.set_xlabel("Time from first frame (s)", fontsize=8.5, color=INK)
    return fig


def overview_page(canvas, filtered, recheck, stats, knee, setup):
    y = start(canvas, "Kinematics and polynomials", "Chapter 04  /  Side-view squat analysis")
    y = para(canvas, y, "Five angular trajectories were reconstructed per repetition from the "
                        "left shoulder, hip, knee and ankle. A fourth-degree polynomial was "
                        "fitted to each trajectory and differentiated in physical time.",
             size=12.6, leading=16.5)
    barbell = setup["barbell_mass_kg"]
    plate_count = setup["plate_count_loaded"]
    plate_mass = setup["plate_mass_kg"]
    loads = {ONLY: barbell, PLATES: barbell + plate_count * plate_mass}
    y = table(canvas, y - 18, ["Condition", "Recording", "Frames", "Reps", "External mass"], [
        [CONDITIONS[c], group.video.iloc[0], str(len(group)),
         str(group.repeticion.nunique()), f"{loads[c]:g} kg"]
        for c, group in filtered.groupby("condicion", sort=False)
    ], [148, 126, 61, 47, CONTENT_W - 382], row_height=24)
    y = para(canvas, y - 11, f"The reported participant mass was {setup['participant_mass_kg']:g} kg "
                             f"and the camera-to-subject distance was {setup['camera_to_subject_m']:g} m. "
                             f"The loaded condition used {plate_count} × {plate_mass:g} kg plates "
                             f"on a {barbell:g} kg barbell.")
    width = 265
    y = heading(canvas, y - 20, "Coordinate system")
    block = para(canvas, y, "The image plane is X-right and Y-up after reversing image Y. "
                            "Absolute angles run counterclockwise from +X. The arrows "
                            "show the directions used to calculate the shank, thigh and "
                            "trunk orientations.", width=width)
    block = para(canvas, block - 10, "A common pixel-to-metre factor would cancel out of the "
                                    "angles. Camera alignment and the sagittal projection "
                                    "remain sources of error. The loaded shoulder is an "
                                    "accepted estimate because the plate obscures it.", width=width)
    example = knee.loc[(ONLY, 1)]
    bottom = embedded_figure(canvas, segment_figure(filtered, int(example.prefit_max_frame)),
                             y + 10, width=184, x=PAGE_W - MARGIN - 191)
    y = min(block, bottom) - 14
    y = heading(canvas, y, "Filter recheck")
    y = para(canvas, y, "The final Chapter 02 export uses the same frame keys and updated YOLO "
                        "landmarks. The filter uses a two-pass, second-order Butterworth design at "
                        "30 fps. Scores below 0.50 are masked and interior gaps of up to two "
                        "frames are interpolated before filtering.")
    rows = []
    for hz in (3, 4, 5):
        subset = recheck.loc[recheck.cutoff.eq(hz)]
        rows.append([f"{hz} Hz", f"{subset.excursion.min():.2f}%",
                     f"{subset.peak.max():.2f}°", f"{int(subset.timing.max())}"])
    y = table(canvas, y - 12, ["Effective cutoff", "Min. hip Y excursion", "Max. knee peak change", "Frames"],
              rows, [112, 129, 160, CONTENT_W - 401], highlight=2)
    para(canvas, y - 12, "The worst case across both conditions is shown at each cutoff, using 6 Hz "
                        "as a sensitivity reference. The lowest passing cutoff is 4 Hz "
                        "(≥96% excursion, ≤1° peak change and ≤1 frame shift). "
                        f"The analysis covers {len(knee)} repetitions and {len(stats)} fitted curves.",
         size=9.7, color=MUTED)
    finish(canvas, 1)


def fitting_page(canvas, degree, coeffs):
    y = start(canvas, "Angular definitions and fit", "Segment and joint angles / degree selection and time derivatives")
    y = heading(canvas, y, "Angular positions before the polynomial fit")
    y = para(canvas, y, "Each segment angle is atan2(−Δv, Δu) from filtered image coordinates "
                        "(u, v). The trunk points hip to shoulder, the thigh knee to hip "
                        "and the shank ankle to knee. Hip flexion is the wrapped difference "
                        "trunk − thigh. Knee flexion is the absolute wrapped difference "
                        "shank − thigh, equivalent here to 180° minus the included knee angle. "
                        "Knee extension corresponds to 0°. A trunk orientation of 90° is vertical.")
    y = heading(canvas, y - 16, "Fourth-degree polynomial in physical time")
    y = para(canvas, y, "<b>z = 2(t − t<sub>0</sub>)/T − 1</b> and "
                        "<b>θ(z) = a<sub>0</sub> + a<sub>1</sub>z + ··· + a<sub>d</sub>z<super>d</super></b>. "
                        "Here t<sub>0</sub> is the first frame time and T is the elapsed time from "
                        "the first to last frame. Each curve is fitted by least squares. The "
                        "knee fits are constrained to stay at or above 0° over the window, "
                        "within numerical tolerance.")
    y = para(canvas, y - 8, "<b>ω = (2/T) dθ/dz</b> and "
                            "<b>α = (2/T)<super>2</super> d<super>2</super>θ/dz<super>2</super></b>. "
                            "The CSV includes both degree and radian units.", size=11.0)
    y = para(canvas, y - 13, "For each candidate degree, seven contiguous blocks of valid interior "
                             "observations were held out in turn, with first and last valid frames "
                             "retained as anchors. Each RMSE was divided by that curve’s observed "
                             "range. Degree 4 gives the lowest mean holdout error across the 55 curves.",
             size=10.3)
    rows = [[
        str(int(row.degree)), f"{row.mean_heldout_rmse_pct_excursion:.2f}%",
        f"{row.median_heldout_rmse_pct_excursion:.2f}%", f"{row.median_rmse_pct_excursion:.2f}%",
        f"{row.worst_max_edge_to_interior_alpha_ratio:.2f}×",
    ] for row in degree.itertuples()]
    y = table(canvas, y - 12, ["Degree", "Mean holdout", "Median holdout", "Median fit RMSE", "Worst edge ratio"],
              rows, [56, 104, 110, 110, CONTENT_W - 380], row_height=19, highlight=2)
    y = para(canvas, y - 9, "Edge ratio is the largest absolute fitted acceleration at flagged "
                            "edges divided by its largest interior value, then maximized across "
                            "curves. Degrees 5–9 reduce fit residuals while increasing the worst edge ratio.",
             size=9.6, color=MUTED)
    c = coeffs.loc[coeffs.condicion.eq(ONLY) & coeffs.repeticion.eq(1)
                   & coeffs.angle.eq("knee_flexion")].iloc[0]
    y = heading(canvas, y - 13, "Example  /  Barbell-only repetition 1, knee")
    formula = f"<b>θ(z) = {c.a0_deg:.4f}</b>"
    for i, value in enumerate([c.a1_deg, c.a2_deg, c.a3_deg, c.a4_deg], 1):
        power = "" if i == 1 else f"<super>{i}</super>"
        formula += f"<b> {'+' if value >= 0 else '−'} {abs(value):.4f}z{power}</b>"
    para(canvas, y, f"{formula} (°), with t<sub>0</sub> = {c.t0_video_s:.3f} s "
                    f"and T = {c.duration_s:.3f} s.", size=10.3)
    finish(canvas, 2)


def condition_page(canvas, curves, summary, chart_file):
    y = start(canvas, "Knee flexion by condition", "Descriptive comparison across the selected repetitions")
    a, b = (summary.loc[(c, "knee_flexion")] for c in (ONLY, PLATES))
    difference = b.mean_prefit_peak_deg - a.mean_prefit_peak_deg
    y = para(canvas, y, f"The mean pre-fit knee-flexion peak was <b>{a.mean_prefit_peak_deg:.1f}°</b> "
                        f"with the barbell alone and <b>{b.mean_prefit_peak_deg:.1f}°</b> with plates. "
                        f"The observed difference was <b>{abs(difference):.1f}° lower</b> with plates "
                        "in these recordings.", size=12.7, leading=16.8)
    y = embedded_figure(canvas, comparison_figure(curves), y - 9, figure_file=chart_file)
    y = para(canvas, y - 3, "Solid lines show the mean pre-fit angle and shading shows "
                           "±1 sample SD between repetitions. Dashed lines show the mean "
                           "polynomial. Each window is mapped to 0–100% without aligning its bottom.",
             size=9.4, color=MUTED)
    y = table(canvas, y - 17, ["Measure", CONDITIONS[ONLY], CONDITIONS[PLATES]], [
        ["Repetitions", f"{int(a.n_reps)}", f"{int(b.n_reps)}"],
        ["Selected duration, mean ± SD", f"{a.window_mean_s:.2f} ± {a.window_sd_s:.2f} s",
         f"{b.window_mean_s:.2f} ± {b.window_sd_s:.2f} s"],
        ["Pre-fit peak, mean ± SD", f"{a.mean_prefit_peak_deg:.1f} ± {a.sd_prefit_peak_deg:.1f}°",
         f"{b.mean_prefit_peak_deg:.1f} ± {b.sd_prefit_peak_deg:.1f}°"],
        ["Pre-fit peak, range", f"{a.min_prefit_peak_deg:.1f}–{a.max_prefit_peak_deg:.1f}°",
         f"{b.min_prefit_peak_deg:.1f}–{b.max_prefit_peak_deg:.1f}°"],
        ["Fitted peak, mean ± SD", f"{a.mean_fit_peak_deg:.1f} ± {a.sd_fit_peak_deg:.1f}°",
         f"{b.mean_fit_peak_deg:.1f} ± {b.sd_fit_peak_deg:.1f}°"],
        ["Median knee fit RMSE", f"{a.median_rmse_deg:.2f}°", f"{b.median_rmse_deg:.2f}°"],
    ], [236, 123, CONTENT_W - 359], row_height=23)
    para(canvas, y - 14, "Each peak is the maximum at the original frame times. The summary gives "
                         "equal weight to each repetition. Repetition variability and tracking "
                         "uncertainty limit what can be attributed to adding plates.",
         size=10.0, color=MUTED)
    finish(canvas, 3)


def derivatives_page(canvas, curves, knee):
    y = start(canvas, "Velocity and acceleration", "Analytic derivatives / knee flexion in real time")
    y = para(canvas, y, "Positive knee angular velocity represents increasing flexion and negative "
                        "velocity represents extension. The derivative curves come directly "
                        "from the fitted polynomial and use each repetition’s own duration.")
    y = embedded_figure(canvas, derivative_figure(curves), y - 14)
    y = para(canvas, y - 4, "The gray angle trace comes from the filtered coordinates. Colored "
                           "traces come from the polynomial. Shaded intervals mark filter edges "
                           "and are excluded from the derivative ranges below.", size=9.6, color=MUTED)
    y = heading(canvas, y - 18, "Interior ranges across all repetitions")
    y = table(canvas, y, ["Quantity", "Minimum", "Maximum"], [
        ["Knee angular velocity", f"{knee.omega_min_interior_deg_s.min():.1f} °/s",
         f"{knee.omega_max_interior_deg_s.max():.1f} °/s"],
        ["Knee angular acceleration", f"{knee.alpha_min_interior_deg_s2.min():.1f} °/s²",
         f"{knee.alpha_max_interior_deg_s2.max():.1f} °/s²"],
    ], [236, 123, CONTENT_W - 359], row_height=23)
    para(canvas, y - 14, "The frame CSV provides angular velocities and accelerations for all "
                         "five fitted trajectories. The condition plot uses normalized time "
                         "only for visual comparison. The derivative calculation uses seconds.",
         size=10.0, color=MUTED)
    finish(canvas, 4)


def quality_page(canvas, curves, summary, knee, stats):
    y = start(canvas, "Fit error and tracking limits",
              "Quality flags to carry into the link-segment model")
    rows = [[LABELS[name], *[
        f"{summary.loc[(condition, name)].median_rmse_deg:.2f}°"
        for condition in (ONLY, PLATES)
    ]] for name in PLOT_ANGLES]
    y = table(canvas, y, ["Median fit RMSE", CONDITIONS[ONLY], CONDITIONS[PLATES]],
              rows, [236, 123, CONTENT_W - 359], row_height=24)
    max_error = knee.peak_fit_minus_prefit_deg.abs().max()
    max_shift = int(knee.peak_shift_frames.abs().max())
    y = para(canvas, y - 14, f"For knee flexion, the largest absolute peak difference between "
                             f"the fit and pre-fit angle was <b>{max_error:.2f}°</b>. Peak timing differed by "
                             f"at most <b>{max_shift} frames</b> ({1000 * max_shift/30:.0f} ms). "
                             "These are comparisons to the filtered 2D observations.")
    y = heading(canvas, y - 19, "Loaded hip and shoulder")
    jumps = int(curves.left_hip_jump_raw_gt_15_px.sum())
    gaps = int(curves.trunk_fit_only.sum())
    short = int(curves.left_shoulder_interpolated_short_gap.sum())
    large = stats.loc[(PLATES, 5)].set_index("angle").peak_fit_minus_prefit_deg.abs()
    y = para(canvas, y, f"The raw loaded hip track has <b>{jumps}</b> flagged frame-to-frame "
                        "steps above 15 px. Those observations were retained in the coordinate "
                        "processing. The plate occludes the shoulder in the loaded view, so the "
                        "estimated shoulder-based angles remain provisional. Loaded repetition 5 "
                        f"has peak differences of <b>{large.trunk:.1f}°</b> in trunk orientation "
                        f"and <b>{large.hip_flexion:.1f}°</b> in hip flexion.")
    y = para(canvas, y - 9, f"The left shoulder has {short} samples interpolated across short gaps "
                            f"before filtering. In loaded repetition 2, {gaps} leading samples "
                            "have no filtered shoulder angle. Trunk and hip pre-fit entries "
                            "are blank there and polynomial-only estimates are flagged.")
    y = heading(canvas, y - 18, "Time window and model handoff")
    y = para(canvas, y, f"Barbell-only repetition 4 begins at {knee.loc[(ONLY, 4)].first_prefit_deg:.1f}° of "
                        "knee flexion. Timing refers to the selected windows. Use the absolute "
                        "segment columns in radians for the later model. Converting pixels "
                        "to metres requires a known length in the plane of motion or a "
                        "calibrated camera and verified plane geometry. Inverse dynamics also "
                        "requires reliable loaded hip and shoulder tracks, segment inertial "
                        "properties and external-force assumptions. "
                        "Foot orientation requires an additional landmark.")
    y = heading(canvas, y - 18, "Inputs and course references")
    y = para(canvas, y, "Cinematica_YOLO_Sentadillas_02.csv and Ventanas_repeticiones_sentadilla.csv "
                        "(11 Dec 2026 working set). Filtering method from 03_Calibration_and_Filtering.pdf. "
                        "Assignment steps 4–7 in Term Project.docx. Angle conventions and signal processing "
                        "from Link-Segment Kinematics and Kinetics, slides 3–5, and Digital Signal "
                        "Processing and Smoothing Techniques, slides 19–24.",
             size=9.7, color=MUTED)
    finish(canvas, 5)


def appendix_page(canvas, page, rep, stats, window, residual_range):
    item = rep.iloc[0]
    t0 = item.time_video_s
    meta = (f"{item.video}  /  frames {int(item.fotograma)}–{int(rep.fotograma.iloc[-1])}  "
            f"/  {rep.time_rep_s.iloc[-1]:.2f} s")
    title = f"{CONDITIONS[item.condicion]} / Repetition {int(item.repeticion):02}"
    y = start(canvas, title, meta, size=24)
    y = para(canvas, y, "Gray shows the angle from filtered coordinates. Color shows the polynomial. "
                        "The vertical line marks the approximate bottom from the window review. Shading "
                        "marks filter edges. Dots on the residual plot mark raw hip jumps.",
             size=9.5, color=MUTED)
    y = embedded_figure(canvas, repetition_figure(rep, window.fondo_aprox_s - t0,
                                                 residual_range), y - 6)
    rows = []
    for angle in PLOT_ANGLES:
        record = stats.loc[angle]
        rows.append([LABELS[angle], f"{int(record.n_observed)}/{int(record.n_frames)}",
                     f"{record.rmse_deg:.2f}°", f"{record.max_abs_error_deg:.2f}°"])
    y = table(canvas, y - 3, ["Angle", "Pre-fit samples", "RMSE", "Largest residual"],
              rows, [199, 105, 85, CONTENT_W - 389], row_height=19)
    jump_count = int(rep.left_hip_jump_raw_gt_15_px.sum())
    gap_count = int(rep.trunk_fit_only.sum())
    note = "The fit metrics use frames with a pre-fit angle."
    if item.condicion == PLATES:
        note += f" The shoulder is estimated and {jump_count} raw hip steps are flagged."
    if gap_count:
        note += f" Dotted segments mark {gap_count} polynomial-only leading frames."
    para(canvas, y - 10, note, size=9.4, color=MUTED)
    finish(canvas, page)


def build(results, windows_path, output, chart_file, setup_path):
    global FONT, BOLD
    FONT, BOLD = register_fonts()
    matplotlib.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
        "axes.labelcolor": INK, "savefig.facecolor": WHITE,
    })
    toc = {
        "filtered": "03_Filtered_Coordinates_02_Reference",
        "recheck": "04_Cutoff_Recheck",
        "curves": "04_Angular_Kinematics",
        "summary": "04_Condition_Summary",
        "coeffs": "04_Polynomial_Coefficients",
        "degree": "04_Degree_Summary",
        "metrics": "04_Fit_Metrics",
    }
    inputs = {key: pd.read_csv(results / f"{name}.csv") for key, name in toc.items()}
    curves = inputs["curves"]
    stats = inputs["metrics"].set_index(["condicion", "repeticion"]).sort_index()
    knee = stats.loc[stats.angle.eq("knee_flexion")]
    summary = inputs["summary"].set_index(["condicion", "angle"])
    windows = pd.read_csv(windows_path).set_index(["video", "condicion", "repeticion"])
    setup = json.loads(setup_path.read_text(encoding="utf-8"))
    residual_range = 5 * np.ceil(knee.max_abs_error_deg.max() / 5)
    output.parent.mkdir(parents=True, exist_ok=True)
    chart_file.parent.mkdir(parents=True, exist_ok=True)
    c = Canvas(str(output), pagesize=A4)
    c.setTitle("04 Kinematics and polynomials")
    c.setSubject("NTUST Biomechanics Term Project | Squat analysis")
    overview_page(c, inputs["filtered"], inputs["recheck"], stats, knee, setup)
    fitting_page(c, inputs["degree"], inputs["coeffs"])
    condition_page(c, curves, summary, chart_file)
    derivatives_page(c, curves, knee)
    quality_page(c, curves, summary, knee, stats)
    for page, ((video, condition, n), rep) in enumerate(
        curves.groupby(["video", "condicion", "repeticion"], sort=False), 6
    ):
        appendix_page(c, page, rep, stats.loc[(condition, n)].set_index("angle"),
                      windows.loc[(video, condition, n)], residual_range)
    c.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=ROOT / "results")
    parser.add_argument("--windows", type=Path,
                        default=ROOT / "inputs" / "Ventanas_repeticiones_sentadilla.csv")
    parser.add_argument("--setup", type=Path, default=ROOT / "inputs" / "Experimental_Parameters.json",
                        help="Reported participant mass, load components and recording distance")
    parser.add_argument("--output", type=Path, default=ROOT / "04_Kinematics_and_Polynomials.pdf")
    parser.add_argument("--chart", type=Path, default=ROOT / "results" / "04_Knee_Flexion_Comparison.png")
    args = parser.parse_args()
    build(args.results_dir, args.windows, args.output, args.chart, args.setup)


if __name__ == "__main__":
    main()
