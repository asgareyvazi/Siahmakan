"""One design system for every deliverable.

The chart templates reviewed in Google Drive are all structural variations of
the same idea: a dark header band, a small number of high-saturation accent
colours on a near-neutral background, one accent reserved for the single point
the chart wants the reader to look at, and almost no chart junk. That visual
language is what this module encodes - not the templates' data, which is
business data (HR, retail sales, branch performance) with no relation to
drilling.

Everything downstream imports from here, so a palette change propagates to the
figures, the Word reports and the deck in one edit.

Colour choices are constrained by two requirements that matter more than taste:
* the four well colours must stay distinguishable in greyscale (the reports are
  printed), so they differ in lightness as well as hue;
* the "attention" accent is reserved, never used for a category, so a reader
  learns that amber always means "this is the finding".
"""
from matplotlib.colors import LinearSegmentedColormap

# --------------------------------------------------------------------------- #
# palette
# --------------------------------------------------------------------------- #
INK = "#12212F"          # near-black for titles and rules
BODY = "#2E3E4E"         # body text
MUTED = "#7A8896"        # captions, axes labels
GRID = "#DDE3E9"         # gridlines and table borders
PAPER = "#FBFCFD"        # figure background
PANEL = "#F1F4F7"        # banded table rows, callout panels
WHITE = "#FFFFFF"

NAVY = "#12395C"         # primary brand colour (document headings, deck chrome)
NAVY_LIGHT = "#2C5F8A"
TEAL = "#0F7A78"
AMBER = "#D98C00"        # reserved attention accent
RED = "#B3261E"          # negative / failure
GREEN = "#2E7D46"        # positive / best in class
SLATE = "#5C6B7A"

# Four wells: ordered dark -> light so they survive greyscale printing.
# Verified: relative luminance 0.022 / 0.065 / 0.270 / 0.384, strictly
# increasing, minimum pair gap 0.043 - the four stay apart in a greyscale print
# and under deuteranopia, where a red/green pair would not.
WELL_COLORS = {
    "SI-006": "#0D2B45",   # deep navy
    "SI-007": "#8C1D18",   # brick
    "SI-008": "#4E9A98",   # mid teal
    "SI-009": "#C9A227",   # ochre
}
WELL_SHORT = {"SI-006": "SI-006", "SI-007": "SI-007", "SI-008": "SI-008", "SI-009": "SI-009"}

# Ordered qualitative ramp for "many categories" charts (Pareto, phases).
CATEGORICAL = [NAVY, TEAL, AMBER, RED, SLATE, NAVY_LIGHT, GREEN, "#8A6FA8", "#4A8FA6", "#A8763E"]

# Diverging / sequential maps for heat-style plots.
SEQ = LinearSegmentedColormap.from_list("siah_seq", ["#F4F7FA", "#9DB9D2", NAVY, INK])
WARN = LinearSegmentedColormap.from_list("siah_warn", ["#FBF6EA", "#F0C86A", AMBER, "#8A4B00"])

# --------------------------------------------------------------------------- #
# typography
# --------------------------------------------------------------------------- #
FONT_STACK = ["DejaVu Sans", "Liberation Sans", "Arial"]
SIZE = {
    "title": 12.5,
    "subtitle": 9.5,
    "axis": 9,
    "tick": 8.5,
    "label": 8.5,
    "annot": 8,
    "caption": 8,
}

# --------------------------------------------------------------------------- #
# matplotlib
# --------------------------------------------------------------------------- #
def apply_mpl_theme(fig_dpi=200):
    """Apply the house style to matplotlib's global rcParams.

    Returns the rcParams dict so callers can keep the previous state if they
    want to restore it (the deck and the reports share a figure cache, and a
    leaked style would silently change both).
    """
    import matplotlib as mpl
    prev = dict(mpl.rcParams)

    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": FONT_STACK,
        "font.size": SIZE["axis"],

        # figure / axes
        "figure.dpi": fig_dpi,
        "savefig.dpi": fig_dpi,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.12,
        "savefig.facecolor": WHITE,
        "figure.facecolor": WHITE,
        "figure.edgecolor": "none",
        "axes.facecolor": WHITE,
        "axes.edgecolor": GRID,
        "axes.linewidth": 0.9,
        "axes.axisbelow": True,
        "axes.titlesize": SIZE["title"],
        "axes.titleweight": "bold",
        "axes.titlecolor": INK,
        "axes.titlelocation": "left",
        "axes.titlepad": 10,
        "axes.labelsize": SIZE["axis"],
        "axes.labelcolor": MUTED,
        "axes.labelpad": 6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.prop_cycle": mpl.cycler(color=CATEGORICAL),

        # grid: horizontal hairlines only, never vertical clutter
        "axes.grid": True,
        "axes.grid.axis": "y",
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "grid.linestyle": "-",
        "grid.alpha": 1.0,

        # ticks
        "xtick.labelsize": SIZE["tick"],
        "ytick.labelsize": SIZE["tick"],
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.labelcolor": BODY,
        "ytick.labelcolor": BODY,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "xtick.major.pad": 6,
        "ytick.major.pad": 6,

        # lines and markers
        "lines.linewidth": 1.9,
        "lines.markersize": 4.5,
        "lines.solid_capstyle": "round",
        "patch.linewidth": 0,

        # legend: flat, frameless, outside the data
        "legend.frameon": False,
        "legend.fontsize": SIZE["label"],
        "legend.labelcolor": BODY,
        "legend.handlelength": 1.6,
        "legend.handletextpad": 0.7,
        "legend.columnspacing": 1.6,
        "legend.borderaxespad": 0.4,

        # annotation
        "text.color": BODY,
        "font.size": SIZE["axis"],
        "axes.formatter.use_mathtext": False,
        "axes.formatter.limits": (-4, 5),
    })
    return prev


def restore_mpl(prev):
    """Undo apply_mpl_theme()."""
    import matplotlib as mpl
    mpl.rcParams.update(prev)


# --------------------------------------------------------------------------- #
# reusable chart furniture
# --------------------------------------------------------------------------- #
def titles(ax, title, subtitle=None, wrap=True):
    """Left-aligned title with a lighter, explanatory second line.

    The subtitle is wrapped to the width of the axes it sits over. An unwrapped
    sentence runs past the plotting area, and since savefig uses bbox_inches
    "tight" the canvas silently grows to accommodate it - the figure then looks
    lopsided, with a wide empty margin to the right of every chart.
    """
    import textwrap as _tw

    if not subtitle:
        ax.set_title(title, loc="left", pad=10)
        return

    nlines = 1
    if wrap:
        fig = ax.get_figure()
        fig_w_in = fig.get_size_inches()[0]
        ax_w_in = ax.get_position().width * fig_w_in
        # DejaVu Sans averages about 0.55 em per character; 72 pt to the inch
        cpl = max(34, int(ax_w_in * 72.0 / (SIZE["subtitle"] * 0.55)))
        if len(subtitle) > cpl:
            subtitle = "\n".join(_tw.wrap(subtitle, cpl))
        nlines = subtitle.count("\n") + 1

    # the title must clear however many subtitle lines sit beneath it
    pad = SIZE["subtitle"] * 1.45 * nlines + 6
    ax.set_title(title, loc="left", pad=pad)
    ax.text(0.0, 1.012, subtitle, transform=ax.transAxes, ha="left", va="bottom",
            fontsize=SIZE["subtitle"], color=MUTED, linespacing=1.35)


def source_note(fig, text, y=-0.005):
    """One muted provenance line at the foot of every figure."""
    fig.text(0.0, y, text, ha="left", va="top", fontsize=SIZE["caption"], color=MUTED)


def value_labels(ax, bars, fmt="{:.0f}", color=None, pad=2, size=None, inside=False):
    """Direct labels on bars - no reader should have to read a gridline."""
    for b in bars:
        w = b.get_width()
        h = b.get_height()
        if w <= 0:
            continue
        if inside:
            ax.text(b.get_x() + w / 2, b.get_y() + h / 2, fmt.format(w),
                    ha="center", va="center", fontsize=size or SIZE["label"],
                    color=WHITE if color is None else color, fontweight="bold")
        else:
            ax.text(b.get_x() + w + pad, b.get_y() + h / 2, fmt.format(w),
                    ha="left", va="center", fontsize=size or SIZE["label"],
                    color=color or BODY)


def hbar_labels(ax, bars, fmt="{:.0f}", pad=0.6, size=None):
    """Horizontal-bar variant of value_labels."""
    span = max((b.get_width() for b in bars), default=1) or 1
    for b in bars:
        ax.text(b.get_width() + span * 0.012, b.get_y() + b.get_height() / 2,
                fmt.format(b.get_width()), va="center", ha="left",
                fontsize=size or SIZE["label"], color=BODY)


def highlight_series(ax, index, color=AMBER, others=SLATE, alpha_other=0.55):
    """Colour one series and mute the rest - the templates' core trick."""
    for i, line in enumerate(ax.get_lines()):
        if i == index:
            line.set_color(color)
            line.set_zorder(5)
            line.set_linewidth(2.6)
        else:
            line.set_color(others)
            line.set_alpha(alpha_other)
            line.set_zorder(2)


def callout(ax, x, y, text, color=AMBER, xytext=None, ha="left"):
    """A short amber note pointing at the one thing that matters."""
    ax.annotate(text, xy=(x, y), xytext=xytext or (x, y),
                fontsize=SIZE["annot"], color=INK,
                bbox=dict(boxstyle="round,pad=0.35,rounding_size=0.2",
                          fc="#FFF8E8", ec=color, lw=0.9),
                arrowprops=dict(arrowstyle="-", color=color, lw=0.9),
                ha=ha, va="center", zorder=10)


# --------------------------------------------------------------------------- #
# document / deck tokens (shared with docx_kit and build_deck)
# --------------------------------------------------------------------------- #
def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


DOC = {
    "heading": NAVY,
    "rule": NAVY,
    "table_header_bg": NAVY,
    "table_header_fg": WHITE,
    "table_stripe": PANEL,
    "table_border": GRID,
    "caption": MUTED,
    "body": BODY,
    "accent": AMBER,
    "good": GREEN,
    "bad": RED,
}
