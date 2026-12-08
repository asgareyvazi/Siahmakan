"""Build all figures with the house design system.

Chart text stays English throughout: matplotlib cannot shape Arabic script, so a
Persian axis label renders as disconnected letters. Persian captions carrying the
meaning live in the documents; each figure is titled in English and referred to
from Persian prose.

Every figure follows the same conventions, which is what makes a set of sixteen
charts read as one report rather than sixteen unrelated images:
  * left-aligned title, optional lighter subtitle stating what to look for;
  * horizontal hairline grid only, no frame, no vertical grid;
  * direct value labels on the marks, so no reader chases a gridline;
  * the four wells always carry the same colour, in lightness order;
  * amber is reserved for "this is the finding" and never used as a category;
  * one muted provenance line at the foot naming the source table.
"""
import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator, FuncFormatter

import design_system as DS
from design_system import (AMBER, BODY, GRID, INK, MUTED, NAVY, PANEL, RED, SLATE,
                           TEAL, WELL_COLORS, WHITE, GREEN)

BASE = "Siahmakan_Analysis"
CALC = f"{BASE}/04_Engineering_Datasets/Calculations"
DAT = f"{BASE}/04_Engineering_Datasets"
WELLS = ["SI-006", "SI-007", "SI-008", "SI-009"]
FIG = f"{BASE}/02_Asset_Comparison/Figures"
WELL_FIG = f"{BASE}/01_Well_Reports"
COL = WELL_COLORS

HOLE_PRETTY = {"26\"": '26"', "17-1/2\"": '17½"', "12-1/4\"": '12¼"',
               "8-3/8\"": '8⅜"', "7\"": '7"', "5-7/8\"": '5⅞"', "9-5/8\"": '9⅝"',
               "13-3/8\"": '13⅜"', "13-5/8\"": '13⅝"', "5\"": '5"', "6-1/8\"": '6⅛"'}

SRC_DDR = "Source: daily drilling reports, 1,237 sheets across four wells."
SRC_OPS = "Source: 24-hour operation table of every daily report (5,038 rows)."

DS.apply_mpl_theme()


def rcsv(p):
    with open(p, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def f(v, d=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def thousands(ax, axis="y"):
    """1,234 instead of 1234 - the reports use thousands separators everywhere."""
    fmt = FuncFormatter(lambda v, _: f"{v:,.0f}")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def _save(fig, path, note):
    """Save, placing the provenance line below every other artist.

    A legend pushed under the axes and the source note both want the same strip
    of paper. Measuring the lowest drawn element and hanging the note beneath it
    removes the collision without hand-tuning a y offset per figure.
    """
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    to_fig = fig.transFigure.inverted()
    lowest = 1.0
    for ax in fig.axes:
        bb = ax.get_tightbbox(rend)
        if bb is not None:
            lowest = min(lowest, to_fig.transform((0, bb.y0))[1])
        leg = ax.get_legend()
        if leg is not None:
            bb = leg.get_window_extent(rend)
            lowest = min(lowest, to_fig.transform((0, bb.y0))[1])
    # a figure-level legend (shared by two panels) hangs below the axes too
    for leg in fig.legends:
        bb = leg.get_window_extent(rend)
        lowest = min(lowest, to_fig.transform((0, bb.y0))[1])
    DS.source_note(fig, note, y=lowest - 0.05)
    fig.savefig(path)
    plt.close(fig)
    return path


# --------------------------------------------------------------------------- #
# per-well figures
# --------------------------------------------------------------------------- #
def depth_time(well, outdir):
    """Depth against rig day: the single most useful per-well picture."""
    rows = [r for r in rcsv(f"{CALC}/depth_time_series.csv") if r["well"] == well]
    if not rows:
        return None
    rows.sort(key=lambda r: f(r["day"], 0))
    x = [f(r["day"]) for r in rows]
    y = [f(r["depth24"]) for r in rows]
    dmax = max(v for v in y if v is not None)

    fig, ax = plt.subplots(figsize=(7.4, 4.1))
    ax.plot(x, y, "-", lw=2.0, color=COL[well], zorder=3, solid_capstyle="round")
    ax.fill_between(x, y, dmax, color=COL[well], alpha=0.07, zorder=1, lw=0)

    # Hole sections as a track on the right: a horizontal rule at each section
    # start, with the size named at its midpoint out in the margin. Placing the
    # labels outside the axes keeps them clear of the drilling curve and clear of
    # each other, which rotated labels at the left edge did not manage.
    secs = [s_ for s_ in rcsv(f"{CALC}/hole_sections.csv")
            if s_["well"] == well and s_["is_completion"] != "True"]
    xpad = max(x) * 1.02
    ax.set_xlim(0, xpad)
    # x in axes-fraction, y in data: labels sit in the right margin, so they
    # never eat plotting width and never collide with the drilling curve
    import matplotlib.transforms as mtransforms
    trk = mtransforms.blended_transform_factory(ax.transAxes, ax.transData)
    for s_ in secs:
        d0, d1 = f(s_["start_depth"]), f(s_["end_depth"])
        if d0 is None or d1 is None or d0 > dmax:
            continue
        ax.plot([0, 1], [d0, d0], color=GRID, lw=1.0, zorder=0,
                transform=trk, clip_on=False)
        mid = (d0 + min(d1, dmax)) / 2
        label = HOLE_PRETTY.get(s_["hole_size"], s_["hole_size"].replace('"', ""))
        ax.text(1.015, mid, label, va="center", ha="left", fontsize=8,
                color=MUTED, zorder=6, transform=trk, clip_on=False)

    # a genuine depth decrease is an engineering event, not a plotting artefact
    for i in range(1, len(y)):
        if y[i] is not None and y[i - 1] is not None and y[i] < y[i - 1] - 50:
            DS.callout(ax, x[i], y[i], f"sidetrack: {y[i-1]:,.0f} to {y[i]:,.0f} m",
                       xytext=(x[i] + max(x) * 0.05, y[i] + dmax * 0.12))
            break

    ax.invert_yaxis()
    ax.set_ylim(dmax * 1.03, -dmax * 0.02)
    ax.set_xlabel("Rig day (spud = day 1)")
    ax.set_ylabel("Measured depth (m MD)")
    ax.yaxis.set_major_locator(MaxNLocator(nbins=7))
    ax.xaxis.set_major_locator(MaxNLocator(nbins=7))
    thousands(ax)
    DS.titles(ax, f"{well} — depth against time",
              "The right-hand track names each hole size. Depth is inverted, so the "
              "line descends as the well gets deeper; flat stretches are time not spent drilling.")
    path = os.path.join(outdir, f"{well}_fig_depth_time.png")
    return _save(fig, path, SRC_DDR + " Depth is the 24:00 value recorded on each report.")


def npt_pareto(well, outdir):
    """Where one well's lost time goes, ranked.

    Deliberately single-axis. The classic Pareto puts a cumulative line on a
    twin axis, which is hard to read on screen and worse in print, and here it
    also collided with the subtitle. The cumulative story is stated in words in
    the subtitle instead, where it is unambiguous.
    """
    rows = [r for r in rcsv(f"{CALC}/npt_by_family.csv") if r["well"] == well]
    rows.sort(key=lambda r: -f(r["hours"], 0))
    rows = [r for r in rows if f(r["hours"], 0) > 0][:9]
    if not rows:
        return None
    vals = [f(r["hours"], 0) for r in rows]
    names = [r["family"] for r in rows]
    tot = sum(vals)
    top3 = sum(vals[:3])

    fig, ax = plt.subplots(figsize=(7.4, 4.0))
    ypos = np.arange(len(names))[::-1]
    colors = [AMBER] + [NAVY] * (len(names) - 1)
    bars = ax.barh(ypos, vals, height=0.62, color=colors, zorder=3)
    ax.set_yticks(ypos)
    ax.set_yticklabels(names, fontsize=8.5)
    ax.grid(axis="x", visible=True)
    ax.grid(axis="y", visible=False)
    for b, v in zip(bars, vals):
        ax.text(v + max(vals) * 0.014, b.get_y() + b.get_height() / 2,
                f"{v:,.0f} h  ({100*v/tot:.0f} %)", va="center", ha="left",
                fontsize=8, color=BODY)
    ax.set_xlim(0, max(vals) * 1.30)
    ax.set_xlabel("Non-productive hours")
    thousands(ax, "x")

    DS.titles(ax, f"{well} — where the lost time comes from",
              f"{tot:,.0f} non-productive hours in total; the top three families "
              f"carry {top3:,.0f} h, or {100*top3/tot:.0f} % of it.")
    path = os.path.join(outdir, f"{well}_fig_npt_pareto.png")
    return _save(fig, path, SRC_DDR + " Family from the type column of the operation table.")


# --------------------------------------------------------------------------- #
# field-wide figures
# --------------------------------------------------------------------------- #
def npt_pct_chart():
    """The headline comparison: NPT share, with the field median as reference."""
    comp = rcsv(f"{CALC}/comparison_matrix.csv")
    vals = [f(r["npt_pct"], 0) for r in comp]
    wells = [r["well"] for r in comp]
    med = float(np.median(vals))
    worst = int(np.argmax(vals))

    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    colors = [AMBER if i == worst else NAVY for i in range(len(vals))]
    bars = ax.bar(wells, vals, width=0.56, color=colors, zorder=3)
    # labels sit inside the bar: a reference line drawn across the plot would
    # otherwise strike through any label placed above a bar top
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v * 0.5, f"{v:.1f} %",
                ha="center", va="center", fontsize=10.5, color=WHITE,
                fontweight="bold", zorder=6)
    ax.axhline(med, color=RED, lw=1.1, ls=(0, (5, 3)), zorder=4)
    ax.set_xlim(-0.62, len(vals) - 0.38)
    ax.text(-0.55, med + 0.9, f"field median {med:.1f} %", ha="left", va="bottom",
            fontsize=8, color=RED)
    ax.set_ylim(0, max(vals) * 1.18)
    ax.set_ylabel("NPT as % of recorded operation time")
    DS.titles(ax, "Non-productive time share by well",
              "Same denominator for all four: every recorded operation hour.")
    path = f"{FIG}/fig_npt_pct.png"
    return _save(fig, path, SRC_OPS + " NPT = rows typed N or U.")


def plan_vs_actual():
    """Two small multiples; the legend sits outside the plotting area."""
    comp = rcsv(f"{CALC}/comparison_matrix.csv")
    wells = [r["well"] for r in comp]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(8.6, 3.7))
    x = np.arange(len(comp))
    w = 0.36

    a1.bar(x - w / 2, [f(r["planned_td_m"], 0) for r in comp], w,
           label="Planned TD", color=GRID, zorder=3)
    a1.bar(x + w / 2, [f(r["final_depth_m"], 0) for r in comp], w,
           label="Final recorded depth", color=NAVY, zorder=3)
    a1.set_xticks(x); a1.set_xticklabels(wells)
    a1.set_ylabel("Depth (m MD)")
    thousands(a1)
    a1.set_ylim(0, max(f(r["planned_td_m"], 0) for r in comp) * 1.18)
    DS.titles(a1, "Depth: plan against outcome", "Metres measured depth.")

    a2.bar(x - w / 2, [f(r["plan_duration_d"], 0) for r in comp], w,
           label="Planned duration", color=GRID, zorder=3)
    a2.bar(x + w / 2, [f(r["calendar_days"], 0) for r in comp], w,
           label="Actual documented days", color=NAVY, zorder=3)
    a2.set_xticks(x); a2.set_xticklabels(wells)
    a2.set_ylabel("Days")
    a2.set_ylim(0, max(f(r["calendar_days"], 0) for r in comp) * 1.18)
    DS.titles(a2, "Duration: plan against outcome", "Elapsed calendar days.")

    # annotate the two worst overruns only - annotating all four would be noise
    over = [(i, f(r["calendar_days"], 0) / f(r["plan_duration_d"], 1)) for i, r in enumerate(comp)]
    over = [o for o in over if o[1] > 1.3]
    for i, ratio in over:
        ax_y = f(comp[i]["calendar_days"], 0)
        a2.annotate(f"{ratio:.1f}× plan", xy=(i + w / 2, ax_y),
                    xytext=(0, 6), textcoords="offset points",
                    ha="center", va="bottom", fontsize=8, color=AMBER, fontweight="bold")

    # one legend for both panels, centred beneath them; _save() then hangs the
    # provenance line below the legend rather than underneath it
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=GRID, label="Programme plan"),
               Patch(facecolor=NAVY, label="Recorded outcome")]
    fig.legend(handles=handles, loc="lower center", ncol=2,
               bbox_to_anchor=(0.5, -0.035))
    fig.subplots_adjust(wspace=0.30, bottom=0.16)
    path = f"{FIG}/fig_plan_vs_actual.png"
    return _save(fig, path, SRC_DDR + " Planned values from the report header on the first sheet.")


def npt_family_chart():
    """Stacked by well, but sorted by total so the reading order is the message."""
    rows = rcsv(f"{CALC}/npt_by_family.csv")
    fams = defaultdict(dict)
    for r in rows:
        fams[r["family"]][r["well"]] = f(r["hours"], 0)
    top = sorted(fams.items(), key=lambda kv: -sum(kv[1].values()))[:9]
    names = [t[0] for t in top][::-1]
    totals = [sum(t[1].values()) for t in top][::-1]

    fig, ax = plt.subplots(figsize=(7.9, 4.3))
    ypos = np.arange(len(names))
    left = np.zeros(len(names))
    for w in WELLS:
        vals = np.array([fams[n].get(w, 0) for n in names])
        ax.barh(ypos, vals, left=left, color=COL[w], label=w, height=0.64, zorder=3)
        left += vals
    ax.set_yticks(ypos)
    ax.set_yticklabels(names, fontsize=8.5)
    ax.grid(axis="x", visible=True)
    ax.grid(axis="y", visible=False)
    for yy, t in zip(ypos, totals):
        ax.text(t + max(totals) * 0.012, yy, f"{t:,.0f} h", va="center",
                fontsize=8, color=BODY)
    ax.set_xlim(0, max(totals) * 1.16)
    ax.set_xlabel("Non-productive hours")
    thousands(ax, "x")
    ax.legend(loc="lower right", ncol=1, title=None)
    DS.titles(ax, "Where the field's lost time accumulates",
              "The two largest families are spread across all four wells. "
              "Contingency is the exception: all 1,834 h are SI-006.")
    path = f"{FIG}/fig_npt_family.png"
    return _save(fig, path, SRC_OPS)


def section_rop():
    """Grouped bars by hole size, wells as the series."""
    rows = [r for r in rcsv(f"{CALC}/hole_sections.csv") if r["is_completion"] != "True"]
    order = ['26"', '17-1/2"', '12-1/4"', '8-3/8"', '7"', '5-7/8"']
    pretty = {"26\"": '26"', "17-1/2\"": '17½"', "12-1/4\"": '12¼"',
              "8-3/8\"": '8⅜"', "7\"": '7"', "5-7/8\"": '5⅞"'}

    fig, ax = plt.subplots(figsize=(7.9, 4.0))
    x = np.arange(len(order))
    w = 0.19
    for i, well in enumerate(WELLS):
        vals = []
        for sz in order:
            v = [f(r["rop_m_per_drill_hour"]) for r in rows
                 if r["well"] == well and r["hole_size"] == sz]
            vals.append(max(v) if v and max(v) is not None else np.nan)
        ax.bar(x + (i - 1.5) * w, vals, w, label=well, color=COL[well], zorder=3)
    ax.set_xticks(x)
    ax.set_xticklabels([pretty[o] for o in order])
    ax.set_xlabel("Hole section (nominal size)")
    ax.set_ylabel("ROP (m per drilling hour)")
    ax.set_ylim(0, max(np.nanmax([b.get_height() for b in ax.patches]), 1) * 1.30)
    ax.legend(loc="upper left", ncol=4, bbox_to_anchor=(0, 1.0))
    DS.titles(ax, "Drilling rate by hole section",
              "Rate on drilling hours only (code 2-1), so tripping and waiting are excluded.")
    path = f"{FIG}/fig_section_rop.png"
    return _save(fig, path, SRC_DDR + " Section from the recorded hole-size column.")


def phase_stack():
    """Stacked to 100 %: the comparison between wells is the mix, not the total."""
    rows = rcsv(f"{CALC}/phase_hours.csv")
    phases = []
    for r in rows:
        if r["phase"] not in phases:
            phases.append(r["phase"])
    phases = [p for p in phases if p != "Unclassified"]
    piv = defaultdict(dict)
    for r in rows:
        piv[r["phase"]][r["well"]] = f(r["hours_total"], 0)
    tot = {w: sum(piv[p].get(w, 0) for p in phases) for w in WELLS}

    fig, ax = plt.subplots(figsize=(8.2, 4.0))
    bottom = np.zeros(len(WELLS))
    # big phases take brand colours; the tail takes muted greys so it stays quiet
    big = sorted(phases, key=lambda p: -sum(piv[p].values()))[:5]
    pal = [NAVY, TEAL, AMBER, "#6D8CA8", RED]
    mute = ["#B8C4CF", "#98A6B3", "#D6DEE6", "#C4CED8", "#8A98A6", "#E2E8EE"]
    mi = 0
    for ph in phases:
        vals = np.array([100 * piv[ph].get(w, 0) / tot[w] if tot[w] else 0 for w in WELLS])
        if ph in big:
            c = pal[big.index(ph)]
        else:
            c = mute[mi % len(mute)]
            mi += 1
        ax.bar(WELLS, vals, bottom=bottom, label=ph, color=c, width=0.58, zorder=3)
        bottom += vals
    ax.set_ylabel("Share of recorded operation time (%)")
    ax.set_ylim(0, 100)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3, fontsize=8)
    DS.titles(ax, "How each well spent its recorded time",
              "Shares are of that well's own hours, so the four bars are comparable "
              "even though the totals differ by a factor of four.")
    path = f"{FIG}/fig_phase_hours.png"
    return _save(fig, path, SRC_OPS + " Phase derived from the operation code.")


def bit_rop_all():
    """Strip plot with a median marker - a box plot hides how few runs there are."""
    rows = [r for r in rcsv(f"{CALC}/bit_run_register.csv") if f(r["rop_m_per_h"])]
    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    rng = np.random.default_rng(7)
    for i, well in enumerate(WELLS):
        d = np.array(sorted(f(r["rop_m_per_h"]) for r in rows if r["well"] == well))
        if not len(d):
            continue
        jitter = rng.uniform(-0.13, 0.13, len(d))
        ax.scatter(np.full(len(d), i) + jitter, d, s=34, color=COL[well],
                   alpha=0.85, edgecolor=WHITE, lw=0.6, zorder=4)
        med = np.median(d)
        ax.plot([i - 0.26, i + 0.26], [med] * 2, color=INK, lw=2.2, zorder=5)
        if i == len(WELLS) - 1:
            # last column: a label to its right would sit against the frame edge
            ax.text(i, med + 0.45, f"median {med:.2f}", va="bottom", ha="center",
                    fontsize=8, color=INK)
        else:
            ax.text(i + 0.30, med, f"median {med:.2f}", va="center",
                    fontsize=8, color=INK)
    ax.set_xticks(range(len(WELLS)))
    ax.set_xticklabels([f"{w}\n(n={len([r for r in rows if r['well']==w])})" for w in WELLS])
    ax.set_xlim(-0.55, len(WELLS) - 0.25)
    ax.set_ylabel("Bit-run ROP (m per rotating hour)")
    ax.set_ylim(0, max(f(r["rop_m_per_h"]) for r in rows) * 1.10)
    DS.titles(ax, "Bit-run rate of penetration by well",
              "Each dot is one run with both footage and rotating hours. "
              "The spread inside a well is larger than the gap between wells.")
    path = f"{FIG}/fig_bit_rop_by_well.png"
    return _save(fig, path, "Source: bit table of each daily report; 108 runs, 58 with footage.")


def bit_footage_chart():
    """Footage per run as a strip plot.

    A violin was tried first and rejected: with 8 to 16 runs per well a kernel
    density implies a smoothness the sample cannot support, and the tails
    suggested bit runs that never happened. Jittered dots plus a median bar state
    exactly what is known.
    """
    rows = [r for r in rcsv(f"{CALC}/bit_run_register.csv") if f(r["footage_m"], 0) > 0]
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    rng = np.random.default_rng(11)
    for i, well in enumerate(WELLS):
        d = np.array([f(r["footage_m"]) for r in rows if r["well"] == well])
        if not len(d):
            continue
        ax.scatter(np.full(len(d), i) + rng.uniform(-0.16, 0.16, len(d)), d,
                   s=30, color=COL[well], alpha=0.9, edgecolor=WHITE, lw=0.6, zorder=4)
        med = float(np.median(d))
        ax.plot([i - 0.28, i + 0.28], [med] * 2, color=INK, lw=2.2, zorder=5)
        ax.text(i, med + 40, f"{med:,.0f} m", ha="center", va="bottom",
                fontsize=7.8, color=INK)
    ax.set_xticks(range(len(WELLS)))
    ax.set_xticklabels([f"{w}\n(n={len([r for r in rows if r['well'] == w])})"
                        for w in WELLS])
    ax.set_xlim(-0.5, len(WELLS) - 0.5)
    ax.set_ylim(0, max(f(r["footage_m"]) for r in rows) * 1.08)
    ax.set_ylabel("Footage per bit run (m)")
    thousands(ax)
    DS.titles(ax, "How far each bit run actually drilled",
              "Each dot is one run; the bar is that well's median. Most runs are "
              "short, and a handful carry the hole.")
    path = f"{FIG}/fig_bit_footage.png"
    return _save(fig, path, SRC_DDR + " Runs with both footage and rotating hours: 58 of 108.")


def mud_chart():
    """Mud weight as small multiples.

    Four overlaid step-lines were unreadable: the wells were drilled in sequence
    so their day axes overlap, and the four traces crossed constantly. One panel
    per well gives each programme room and keeps a common y scale, so the panels
    can still be compared by eye.
    """
    fig, axes = plt.subplots(2, 2, figsize=(8.4, 5.2), sharey=True)
    for ax, well in zip(axes.ravel(), WELLS):
        pts = [(f(r["rig_days"]), f(r["value"]))
               for r in rcsv(f"{DAT}/{well}_mud.csv")
               if r["param"] == "mw" and f(r["value"])]
        pts.sort()
        if pts:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            ax.plot(xs, ys, "-", lw=1.6, color=COL[well], zorder=3)
            ax.fill_between(xs, ys, 60, color=COL[well], alpha=0.08, lw=0, zorder=1)
            mx = max(ys)
            j = ys.index(mx)
            ax.plot([xs[j]], [mx], "o", ms=4.5, color=COL[well], mec=WHITE, mew=1, zorder=5)
            ax.annotate(f"max {mx:.0f}", xy=(xs[j], mx), xytext=(0, 7),
                        textcoords="offset points", ha="center", fontsize=7.5,
                        color=BODY)
            ax.set_title(well, loc="left", fontsize=10, pad=6)
        ax.set_ylim(58, 156)
        ax.set_xlabel("Rig day", fontsize=8)
    for ax in axes[:, 0]:
        ax.set_ylabel("Mud weight (pcf)")
    fig.subplots_adjust(hspace=0.52, wspace=0.12, top=0.82)
    fig.text(0.0, 0.985, "Mud weight through each well", fontsize=13.5,
             fontweight="bold", color=INK, ha="left", va="top")
    fig.text(0.0, 0.938, "Recorded at 24:00 each day. Consecutive daily values are "
             "joined, so a near-vertical segment is a one-day change in the "
             "programme, not missing data.", fontsize=8.6, color=MUTED,
             ha="left", va="top")
    path = f"{FIG}/fig_mud_weight.png"
    return _save(fig, path, "Source: mud properties block of each daily report. "
                            "Common 58-156 pcf scale on all four panels.")


def integrity_chart():
    """Completion / integrity / hole-problem hours by well (deck slide 7)."""
    cats = {"Completion & intervention": [], "Perforation": [], "Well control": [],
            "Stuck pipe": [], "Fishing": []}
    for w in WELLS:
        codes = {r["code"]: float(r["hours"] or 0)
                 for r in rcsv(f"{CALC}/operation_codes.csv") if r["well"] == w}
        ph = {r["phase"]: float(r["hours_total"] or 0)
              for r in rcsv(f"{CALC}/phase_hours.csv") if r["well"] == w}
        cats["Completion & intervention"].append(ph.get("Completion & Intervention", 0))
        cats["Perforation"].append(codes.get("5-6", 0))
        cats["Well control"].append(codes.get("10-5", 0))
        cats["Stuck pipe"].append(codes.get("10-3", 0))
        cats["Fishing"].append(codes.get("10-4", 0))

    fig, ax = plt.subplots(figsize=(7.6, 3.7))
    x = np.arange(len(WELLS))
    w = 0.155
    # amber only on well control: it is the one category that is a hazard
    pal = [NAVY, TEAL, AMBER, SLATE, "#9DB0C0"]
    for i, (name, vals) in enumerate(cats.items()):
        bars = ax.bar(x + (i - 2) * w, vals, w, label=name.replace("&", "and"),
                      color=pal[i], zorder=3)
        top = max(vals)
        if top > 0:
            j = int(np.argmax(vals))
            ax.text(x[j] + (i - 2) * w, top + max(max(v) for v in cats.values()) * 0.02,
                    f"{top:,.0f}", ha="center", va="bottom", fontsize=7.5, color=BODY)
    ax.set_xticks(x); ax.set_xticklabels(WELLS)
    ax.set_ylabel("Recorded hours")
    thousands(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3, fontsize=8)
    DS.titles(ax, "Integrity and hole-problem time by well",
              "Hours recorded, not a severity index. Only SI-009 carries a "
              "documented influx.")
    path = f"{FIG}/fig_integrity_hours.png"
    return _save(fig, path, SRC_OPS)


def main():
    os.makedirs(FIG, exist_ok=True)
    made = []
    for w in WELLS:
        d = os.path.join(WELL_FIG, w, "Figures")
        os.makedirs(d, exist_ok=True)
        for fn in (depth_time, npt_pareto):
            p = fn(w, d)
            if p:
                made.append(p)
    for fn in (bit_rop_all, npt_family_chart, section_rop, phase_stack,
               plan_vs_actual, npt_pct_chart, mud_chart, bit_footage_chart,
               integrity_chart):
        made.append(fn())
    print(f"{len(made)} figures written")
    for p in made:
        print("  " + p)
    return made


if __name__ == "__main__":
    main()
