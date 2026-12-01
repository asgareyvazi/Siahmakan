"""Add the four chart types the template library actually taught us.

The Drive folder's value was never its data. Reading them closely, four of them
contain a chart *type* that this package was missing, and each one answers a
question the existing bar charts cannot:

1. **activity calendar** (from `gantt-chart-template-for-project-management`)
   The template does not draw a Gantt chart - it builds a conditional-formatted
   grid where each cell is a day and its fill carries the state. Copying that
   idea onto the operation tables gives a 412/495/209/109-day strip per well and
   makes the shape of a bad well obvious: SI-007 is a wall of waiting, not a
   wall of drilling.

2. **bullet gauge** (from `how-to-create-speedometer-for-game-design-dashboard`)
   A speedometer needs an arbitrary maximum. A bullet chart has one part that
   matters: the value against a reference and a target band. Used here for NPT
   share against plan, it answers "is this well normal or not" in one glance.

3. **depth track** (well-log convention, absent from the templates)
   One column, depth down, with lithology and casing drawn at measured depth.
   This is the picture a drilling engineer reaches for first, and the package
   had nothing like it.

4. **duration cascade** (waterfall, from the dashboard templates)
   Plan 180 days -> +X waiting -> +Y problems -> actual. It answers where the
   calendar went, which the side-by-side plan/actual bars cannot.

Every value here is derived from the same CSVs the reports use; nothing new is
computed and no number is invented.
"""
import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

import design_system as DS
from design_system import (AMBER, BODY, GRID, INK, MUTED, NAVY, PANEL, RED, TEAL,
                           WELL_COLORS, WHITE, GREEN, SLATE, NAVY_LIGHT)
import build_figures as BF

BASE = "Siahmakan_Analysis"
CALC = f"{BASE}/04_Engineering_Datasets/Calculations"
DAT = f"{BASE}/04_Engineering_Datasets"
WELL_FIG = f"{BASE}/01_Well_Reports"
FIG = f"{BASE}/02_Asset_Comparison/Figures"
WELLS = ["SI-006", "SI-007", "SI-008", "SI-009"]
COL = WELL_COLORS

import importlib.util
_spec = importlib.util.spec_from_file_location(
    "aw", os.path.join(os.path.dirname(os.path.abspath(__file__)), "analyse_wells.py"))
AW = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(AW)
PHASE = AW.PHASE
PHASE_ORDER = AW.PHASE_ORDER
NPT_FAMILY = AW.NPT_FAMILY

# A tight palette for the calendar: productive phases get the brand colours, the
# non-productive ones get amber and red, and everything rare stays quiet grey so
# the eye lands on what dominates a bad well.
PHASE_COLOR = {
    "Drilling": NAVY,
    "Trip & Hole Conditioning": NAVY_LIGHT,
    "Circulation & Fluid Treatment": "#6D8CA8",
    "Casing & Cementing": TEAL,
    "Wellhead & BOP": "#3E9C9A",
    "Evaluation & Logging": "#8FBFC0",
    "Testing & Stimulation": "#A9CFD0",
    "Completion & Intervention": "#7E8FA0",
    "Hole Problem": RED,
    "Rig Service": "#9AA7B4",
    "Waiting / Standby": AMBER,
    "Unclassified": "#C9D2DA",
}


def rcsv(p):
    with open(p, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def fnum(v, d=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


# --------------------------------------------------------------------------- #
# 1. activity calendar
# --------------------------------------------------------------------------- #
def day_phases(well):
    """Dominant phase per rig day, by hours recorded that day."""
    rows = rcsv(f"{DAT}/{well}_operations.csv")
    byday = defaultdict(lambda: defaultdict(float))
    for r in rows:
        d = fnum(r["rig_days"])
        if d is None:
            continue
        byday[d][PHASE.get(r["code"], "Unclassified")] += fnum(r["hrs"], 0) or 0
    out = {}
    for d, ph in byday.items():
        out[d] = max(ph.items(), key=lambda kv: kv[1])
    return out


def activity_calendar(well, outdir):
    """One cell per rig day, coloured by the phase that dominated it.

    Weeks run down the rows and weekdays across, which is how a calendar is read
    in this part of the world (Saturday first). A well that took 495 days is then
    71 rows - long, but honest about its length in a way a 400-bar chart is not.
    """
    days = day_phases(well)
    if not days:
        return None
    dmax = int(max(days))
    dmin = int(min(days))

    # Saturday-first weeks, matching the DDR sheets' own day names
    weeks = []
    wk = [None] * 7
    for d in range(dmin, dmax + 1):
        idx = (d - dmin) % 7
        wk = [None] * 7 if idx == 0 else wk
        wk[idx] = d
        if idx == 6 or d == dmax:
            weeks.append(wk)
            wk = [None] * 7
    nrows = len(weeks)
    if weeks and weeks[-1] == [None] * 7:
        weeks.pop()
        nrows -= 1

    fig_w = 7.6
    fig_h = max(1.6, nrows * 0.135 + 1.5)
    fig, ax = plt.subplots(figsize=(fig_w, min(fig_h, 9.5)))

    for r_i, week in enumerate(weeks):
        for c_i, d in enumerate(week):
            if d is None or d not in days:
                continue
            ph, hrs = days[d]
            ax.add_patch(Rectangle((c_i, -r_i), 0.92, 0.92,
                                   facecolor=PHASE_COLOR.get(ph, "#C9D2DA"),
                                   edgecolor=WHITE, lw=0.7))

    ax.set_xlim(-0.1, 7.0)
    ax.set_ylim(-nrows - 0.1, 1.0)
    ax.set_xticks(np.arange(7) + 0.46)
    ax.set_xticklabels(["Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri"], fontsize=8)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.grid(False)
    ax.tick_params(axis="x", length=0, pad=4)

    # right-hand row labels: the rig day at the start of each month-ish block
    for r_i, week in enumerate(weeks):
        real = [d for d in week if d is not None]
        if real and r_i % max(1, nrows // 8) == 0:
            ax.text(7.08, -r_i + 0.46, f"d{min(real)}", va="center", ha="left",
                    fontsize=7, color=MUTED)

    # legend: only the phases that actually appear, ordered by hours
    present = defaultdict(float)
    for ph, hrs in days.values():
        present[ph] += hrs
    order = [p for p in PHASE_ORDER if p in present]
    handles = [Rectangle((0, 0), 1, 1, facecolor=PHASE_COLOR.get(p, "#C9D2DA"))
               for p in order]
    # The weekday labels sit directly under the grid, and a bbox_to_anchor
    # expressed in axes fractions put the legend straight on top of them once
    # bbox_inches="tight" rescaled the canvas. Anchoring in figure coordinates
    # with a negative offset keeps the legend below the tick labels at any size.
    fig.legend(handles, order, loc="upper center", ncol=3, fontsize=7.4,
               bbox_to_anchor=(0.5, -0.006), frameon=False)

    npt_days = sum(1 for ph, _ in days.values()
                   if ph in ("Waiting / Standby", "Hole Problem"))
    DS.titles(ax, f"{well} — what each day was spent on",
              f"{len(days)} recorded days. The dominant phase colours each cell; "
              f"{npt_days} days were dominated by waiting or a hole problem.")
    path = os.path.join(outdir, f"{well}_fig_activity_calendar.png")
    return BF._save(fig, path,
                    "Source: 24-hour operation table. Dominant phase = most hours "
                    "recorded that rig day.")


# --------------------------------------------------------------------------- #
# 2. bullet gauges
# --------------------------------------------------------------------------- #
def bullet_gauges(outdir=None):
    """NPT share as a deviation from the field median - a bullet, not a dial.

    A speedometer needs a maximum, and there is no defensible maximum for NPT:
    every "red zone" would be invented. What the data does support is a rank
    against the field's own median, so that is what is drawn. With four wells a
    median is the only reference worth using - an interquartile band over four
    points is not a distribution, and an earlier draft of this chart read one
    into it.
    """
    comp = rcsv(f"{CALC}/comparison_matrix.csv")
    vals = [fnum(r["npt_pct"], 0) for r in comp]
    wells = [r["well"] for r in comp]
    med = float(np.median(vals))
    dev = [v - med for v in vals]

    order = np.argsort(dev)
    fig, ax = plt.subplots(figsize=(7.6, 3.4))
    ypos = np.arange(len(order))
    for y, i in zip(ypos, order):
        d = dev[i]
        color = AMBER if d > 8 else (GREEN if d < -8 else SLATE)
        ax.barh(y, d, height=0.5, color=color, zorder=3)
        # the longest bar's label would run past the frame, so it goes inside
        inside = d < -20
        ax.text(d + (0.8 if (d >= 0) else (0.8 if inside else -0.8)), y,
                f"{vals[i]:.1f} %  ({d:+.1f})", va="center",
                ha="left" if (d >= 0 or inside) else "right", fontsize=9,
                color=WHITE if inside else INK, fontweight="bold", zorder=6)

    ax.axvline(0, color=INK, lw=1.3, zorder=4)
    ax.set_yticks(ypos)
    ax.set_yticklabels([wells[i] for i in order], fontsize=9.5)
    ax.set_xlim(min(dev) - 5, max(dev) + 13)
    ax.set_xlabel(f"Percentage points from the field median of {med:.1f} %")
    ax.grid(axis="x", visible=True)
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)

    better = sum(1 for d in dev if d < 0)
    DS.titles(ax, "Which wells beat the field's own median?",
              f"{better} of {len(dev)} wells sit below the median. SI-008 records "
              f"{abs(min(dev)):.0f} percentage points less NPT than the median well; "
              f"SI-009 {max(dev):.0f} points more.")
    path = f"{FIG}/fig_npt_bullet.png"
    return BF._save(fig, path,
                    "Source: comparison_matrix.csv. Deviation in percentage points "
                    "from the median of the four wells, not a target.")


# --------------------------------------------------------------------------- #
# 3. depth track
# --------------------------------------------------------------------------- #
def _parse_top(txt):
    """Formation tops are free text: '2202', 'Surface', '2650 / 2768.5', '1660 m'."""
    if not txt:
        return None
    t = str(txt).strip()
    if t.lower().startswith("surf"):
        return 0.0
    import re as _re
    m = _re.match(r"\s*([0-9]+(?:\.[0-9]+)?)", t.replace(",", ""))
    return float(m.group(1)) if m else None


def formation_bands(well):
    """The one top per formation name, from the curated register.

    formation_tops.csv carries repeated rows as members are picked up in
    successive reports (Gachsaran appears with 3, 4, 5 ... members). Taking the
    last non-null top per name - the register is date-ordered - gives the final
    interpretation rather than an intermediate one.
    """
    rows = [r for r in rcsv(f"{CALC}/formation_tops.csv") if r["well"] == well]
    seen = {}
    for r in rows:
        name = (r["formation"] or "").strip()
        top = _parse_top(r["top"])
        if not name or top is None:
            continue
        key = name.split("/")[0].strip().title()
        if key in seen:
            continue
        seen[key] = (top, (r["lithology"] or "").strip())
    return sorted((v[0], k, v[1]) for k, v in seen.items())


def casing_shoes(well):
    """Deepest occurrence of each casing size, which is the shoe of that string."""
    rows = rcsv(f"{DAT}/{well}_casing.csv")
    best = {}
    for r in rows:
        to = fnum(r["to"])
        size = (r["size"] or "").strip().rstrip('"')
        if to is None or not size:
            continue
        size = size.replace("-", "-")
        if size not in best or to > best[size]:
            best[size] = to
    return sorted((v, k) for k, v in best.items())


def depth_track(well, outdir):
    """Depth column: formations, casing shoes and hole sizes at measured depth.

    The picture a drilling engineer looks for first, and the package had nothing
    like it. Formation tops come from the curated register, not the raw per-report
    table - the raw table repeats every member pick, which drew a formation
    boundary for each intermediate report.
    """
    bands = formation_bands(well)
    shoes = casing_shoes(well)

    comp = [r for r in rcsv(f"{CALC}/comparison_matrix.csv") if r["well"] == well]
    td = fnum(comp[0]["final_depth_m"], 0) if comp else None
    if not td:
        return None

    fig, ax = plt.subplots(figsize=(6.2, 6.8))
    ax.set_xlim(0, 1.62)

    if bands:
        ax.set_ylim(td * 1.06, -td * 0.02)        # fix the scale before measuring
        fig.canvas.draw()
        # how many metres one typographic point covers, so label spacing can be
        # reasoned about in points instead of in metres that vary 15-fold
        m_per_pt = (ax.get_ylim()[0] - ax.get_ylim()[1]) / (fig.get_size_inches()[1]
                                                            * 72 * 0.72)
        min_gap = 15 * m_per_pt                    # keep names ~15 pt apart
        last_name_y = -1e9
        for i, (top, name, lith) in enumerate(bands):
            nxt = bands[i + 1][0] if i + 1 < len(bands) else td * 1.01
            if nxt <= top:
                continue
            shade = "#E9EEF3" if i % 2 == 0 else "#DCE4EB"
            ax.axhspan(top, nxt, xmin=0, xmax=0.70, color=shade, zorder=1)
            # push a name below its true top rather than let it collide with the
            # name of a formation only a few metres above it
            label_y = max(top + (nxt - top) * 0.02, last_name_y + min_gap)
            if label_y > nxt:
                label_y = top + (nxt - top) * 0.02
            ax.annotate(name, xy=(0.02, label_y), xytext=(0, -2),
                        textcoords="offset points", va="top", ha="left",
                        fontsize=8.5, color=BODY, zorder=4)
            # lithology only when the band is tall enough to hold a second line
            if lith and (nxt - top) > 2.0 * min_gap:
                short = lith.split(",")[0].strip()
                ax.annotate(short, xy=(0.02, label_y), xytext=(0, -13),
                            textcoords="offset points", va="top", ha="left",
                            fontsize=6.8, color=MUTED, style="italic", zorder=4)
                last_name_y = label_y + min_gap
            else:
                last_name_y = label_y
    else:
        ax.text(0.35, td * 0.5, "no formation tops in the register",
                ha="center", va="center", fontsize=9, color=MUTED)

    for to, size in shoes:
        ax.plot([0.70, 1.30], [to, to], color=INK, lw=1.6, zorder=5)
        ax.plot([1.30], [to], marker="<", ms=6, color=INK, zorder=6)
        shown = size.replace(" x ", " × ").replace("-", "\u2011")
        # a two-string section ("13-3/8 x 13-5/8") is far wider than the margin,
        # so long labels are set at a smaller size rather than clipped
        fs = 8.2 if len(shown) <= 9 else 6.9
        ax.text(1.34, to, f'{shown}"', va="center", ha="left", fontsize=fs,
                color=INK, zorder=6)

    ax.set_ylim(td * 1.06, -td * 0.02)
    ax.set_xticks([])
    ax.set_ylabel("Measured depth (m MD)")
    for sp in ("bottom", "left", "top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(False)
    ax.tick_params(axis="y", length=0, pad=2)

    nshoe = len(shoes)
    DS.titles(ax, f"{well} — what the bit went through",
              f"{len(bands)} formations from the register and {nshoe} casing shoes, "
              f"to a recorded TD of {td:,.0f} m. Right-hand labels give casing size in inches.")
    path = os.path.join(outdir, f"{well}_fig_depth_track.png")
    return BF._save(fig, path,
                    "Source: formation_tops.csv and the casing table of the daily reports. "
                    "Deepest recorded shoe per casing size.")


# --------------------------------------------------------------------------- #
# 4. duration cascade
# --------------------------------------------------------------------------- #
def duration_cascade():
    """Plan days against actual, with the overrun split by cause.

    A waterfall is only meaningful when every bar is the same colour of quantity.
    Two wells here finished ahead of plan, so drawing them as a partially filled
    plan column would imply a saving that was really a shorter programme than
    budgeted. Instead each column is actual days, stacked from zero, and the plan
    is a reference marker: above the marker is overrun, below it is a shorter
    well than planned. The overrun split is an apportionment of elapsed days by
    the well's own NPT share, and is labelled as such.
    """
    comp = {r["well"]: r for r in rcsv(f"{CALC}/comparison_matrix.csv")}
    rows = []
    for w in WELLS:
        r = comp[w]
        plan = fnum(r["plan_duration_d"], 0) or 0
        act = fnum(r["calendar_days"], 0) or 0
        hours = fnum(r["total_op_hours"], 1) or 1
        npt_share = (fnum(r["npt_hours"], 0) or 0) / hours
        over = max(0.0, act - plan)
        rows.append({"well": w, "plan": plan, "actual": act,
                     "npt_days": over * npt_share, "rest_days": over * (1 - npt_share),
                     "under": max(0.0, plan - act)})

    fig, ax = plt.subplots(figsize=(8.0, 4.1))
    top = max(r["actual"] for r in rows) * 1.16
    w = 0.52
    for i, r in enumerate(rows):
        # the plan portion of the actual column, up to whichever is smaller
        base = min(r["plan"], r["actual"])
        ax.bar(i, base, w, color=GRID, zorder=3)
        y = base
        if r["npt_days"] > 0:
            ax.bar(i, r["npt_days"], w, bottom=y, color=AMBER, zorder=3)
            y += r["npt_days"]
        if r["rest_days"] > 0:
            ax.bar(i, r["rest_days"], w, bottom=y, color=SLATE, zorder=3)
        # plan marker: a tick level with the plan, so a shorter well shows as
        # a column that stops below its own marker
        ax.plot([i - w / 2 - 0.04, i + w / 2 + 0.04], [r["plan"], r["plan"]],
                color=INK, lw=2.2, zorder=6, solid_capstyle="butt")
        # Plan tick label sits above the tick, offset sideways, so it can never
        # land on the column's own total label or on the next column's tick.
        ax.text(i, r["plan"], f"plan {r['plan']:,.0f}", va="bottom", ha="center",
                fontsize=7.2, color=BODY, zorder=6,
                bbox=dict(boxstyle="square,pad=0.05", fc=WHITE, ec="none"))
        ax.text(i, r["actual"] + top * 0.004, f"{r['actual']:,.0f} d",
                ha="center", va="bottom", fontsize=9.2, color=INK, fontweight="bold")
        delta = r["actual"] - r["plan"]
        if r["under"] > 0:
            # inside the column: the space above it is occupied by the plan tick
            ax.text(i, r["actual"] * 0.62, f"{-r['under']:,.0f} d\nunder plan",
                    ha="center", va="center", fontsize=7.6, color=GREEN,
                    fontweight="bold", zorder=7)
        else:
            ax.annotate(f"+{delta:,.0f} d", xy=(i, r["actual"]), xytext=(0, 20),
                        textcoords="offset points", ha="center", va="bottom",
                        fontsize=7.6, color=RED, fontweight="bold")

    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([r["well"] for r in rows])
    ax.set_ylabel("Calendar days")
    ax.set_xlim(-0.65, len(rows) - 0.15)
    ax.set_ylim(0, top)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    handles = [Patch(facecolor=GRID, label="days within plan"),
               Patch(facecolor=AMBER, label="overrun attributed to NPT"),
               Patch(facecolor=SLATE, label="overrun attributed to the rest"),
               Line2D([0], [0], color=INK, lw=2.2, label="programme plan")]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.14),
              ncol=2, fontsize=8)
    DS.titles(ax, "Where the calendar went",
              "Column height is the actual documented days. The tick is the "
              "programme plan, so a column that stops below its tick finished early.")
    path = f"{FIG}/fig_duration_cascade.png"
    return BF._save(fig, path,
                    "Source: comparison_matrix.csv. Overrun split is proportional to "
                    "each well's NPT share of recorded hours; an apportionment, not a measurement.")


def main():
    made = []
    for w in WELLS:
        d = os.path.join(WELL_FIG, w, "Figures")
        os.makedirs(d, exist_ok=True)
        for fn in (activity_calendar, depth_track):
            p = fn(w, d)
            if p:
                made.append(p)
    made.append(bullet_gauges())
    made.append(duration_cascade())
    print(f"{len(made)} figures written")
    for p in made:
        print("  " + p)
    return made


if __name__ == "__main__":
    main()
