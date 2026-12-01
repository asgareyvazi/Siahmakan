"""Geometric QA for every generated figure.

There is no DOCX/PPTX renderer in this environment, so figures are the one part
of the package whose appearance can actually be inspected. Eyeballing seventeen
charts after each change does not scale and misses the obvious: a legend drawn
over a bar, a value label the reference line cuts in half, a subtitle that runs
past the plotting area and silently widens the canvas under bbox_inches="tight".

This script rebuilds the figures with a save hook that measures the rendered
geometry of every text box and legend, then fails on:

  * two text boxes that overlap by more than 2 pt in both axes;
  * any text that falls outside the canvas;
  * a legend whose box covers a data mark.

Exit code is non-zero if anything fails, so it belongs in the pipeline after
build_figures.py.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matplotlib
matplotlib.use("Agg")
import build_figures as BF
import matplotlib.pyplot as plt

problems = []

def audit(name, fig):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    H = fig.bbox.height
    W = fig.bbox.width
    # collect text artists per axes
    for ai, ax in enumerate(fig.axes):
        txts = [t for t in ax.texts if t.get_text().strip() and t.get_visible()]
        boxes = []
        for t in txts:
            try:
                bb = t.get_window_extent(r)
            except Exception:
                continue
            boxes.append((t.get_text()[:34].replace("\n", " "), bb))
            if bb.x0 < -2 or bb.y0 < -2 or bb.x1 > W + 2 or bb.y1 > H + 2:
                problems.append(f"{name}: text outside canvas: {t.get_text()[:40]!r}")
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i][1], boxes[j][1]
                ov = a.intersection(a, b)
                if ov is not None and ov.width > 2 and ov.height > 2:
                    problems.append(
                        f"{name}: text overlap {boxes[i][0]!r} <-> {boxes[j][0]!r}")
    # legend against text: the check that was missing when a legend landed
    # squarely on a row of tick labels and every test still passed
    for ax in fig.axes:
        leg = ax.get_legend()
        legs = [leg] if leg is not None else []
        for L in legs + list(fig.legends):
            lb = L.get_window_extent(r)
            for t in list(ax.texts) + list(ax.get_xticklabels()) + list(ax.get_yticklabels()):
                if not t.get_text().strip() or not t.get_visible():
                    continue
                try:
                    tb = t.get_window_extent(r)
                except Exception:
                    continue
                ov = lb.intersection(lb, tb)
                if ov is not None and ov.width > 4 and ov.height > 3:
                    problems.append(
                        f"{name}: legend covers text {t.get_text()[:24]!r}")
                    break

    # legend on data
    for ax in fig.axes:
        leg = ax.get_legend()
        if leg is None:
            continue
        lb = leg.get_window_extent(r)
        for p in ax.patches:
            try:
                pb = p.get_window_extent(r)
            except Exception:
                continue
            ov = lb.intersection(lb, pb)
            if ov is not None and ov.width > 4 and ov.height > 4:
                problems.append(f"{name}: legend covers a bar")
                break

def run():
    import matplotlib.pyplot as plt
    outs = {}
    orig_save = BF._save
    def cap(fig, path, note):
        audit(os.path.basename(path), fig)
        return orig_save(fig, path, note)
    BF._save = cap
    BF.main()
    # the template-derived figures are produced by a second module; audit them
    # through the same hook or half the figure set goes unchecked
    import importlib
    try:
        BFT = importlib.import_module("build_figures_templates")
        BFT.BF = BF
        BFT.main()
    except Exception as exc:          # a missing module must not mask the audit
        problems.append(f"template figures could not be audited: {exc}")
    return problems

ps = run()
print("\n=== FIGURE AUDIT ===")
if not ps:
    print("0 problems across every figure")
else:
    seen = sorted(set(ps))
    for p in seen:
        print(" -", p)
    print(f"{len(seen)} unique problem(s)")

raise SystemExit(1 if ps else 0)
