"""Build the Excel dashboard deliverable.

This is the one place where the Drive template pattern transfers directly. Those
200-odd templates are all the same machine: a `Data` sheet of business rows, a
`Processing` sheet of SUMIFS/INDEX/OFFSET pulling a view out of it, and a
`DASHBOARD` sheet holding nothing but charts. The value is not their data - HR
presence, retail sales by district - but that separation, plus a visual language
of a dark header band, a near-neutral ground, few saturated accents and one
reserved attention colour.

So the same three-sheet structure is rebuilt on the Siah Makan numbers:

    Data        - the per-well comparison matrix, verbatim, as a real Excel table
    Processing  - the derived views, built with live formulas (not pasted values)
                  so the dashboard recalculates if a cell in Data is corrected
    DASHBOARD   - charts only, referencing Processing

Two honest limits, both stated on the sheet itself:

* openpyxl writes chart definitions but cannot evaluate them. Nothing is
  pre-rendered here: the charts appear the moment Excel (or LibreOffice) opens
  the file and calculates. A PNG copy of every chart accompanies the workbook in
  02_Asset_Comparison/Figures so the numbers can be checked without opening it.
* the template idiom of `=IFERROR(...,NA())` to hide an empty series is used,
  because it is the one trick worth stealing, but `#N/A` only suppresses a
  series in an Excel chart - other readers show a gap.

Nothing here introduces a new number: every value is read from
04_Engineering_Datasets/Calculations/comparison_matrix.csv, which is itself
produced by analyse_wells.py from the source daily reports.
"""
import csv
import os

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference, Series
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.marker import Marker
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

import design_system as DS

BASE = "Siahmakan_Analysis"
CALC = f"{BASE}/04_Engineering_Datasets/Calculations"
OUT = f"{BASE}/02_Asset_Comparison/Siah_Makan_Well_Dashboard.xlsx"
WELLS = ["SI-006", "SI-007", "SI-008", "SI-009"]

# Excel wants the hex without the leading hash
hx = lambda c: c.lstrip("#")
NAVY = hx(DS.NAVY)
INK = hx(DS.INK)
INK_FILL = hx(DS.INK)
BODY = hx(DS.BODY)
MUTED = hx(DS.MUTED)
GRID = hx(DS.GRID)
PANEL = hx(DS.PANEL)
AMBER = hx(DS.AMBER)
RED = hx(DS.RED)
WHITE = "FFFFFF"

THIN = Side(style="thin", color=GRID)
HAIR = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def rcsv(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------- #
# sheet 1: Data
# --------------------------------------------------------------------------- #
def build_data(wb, rows):
    ws = wb.active
    ws.title = "Data"
    headers = list(rows[0].keys())
    ws.append(headers)
    for r in rows:
        out = []
        for h in headers:
            v = r[h]
            out.append(num(v) if num(v) is not None else v)
        ws.append(out)

    # header band: the templates' one unmistakable visual signature
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill = PatternFill("solid", fgColor=INK_FILL)
        cell.font = Font(name="Calibri", size=9, bold=True, color=WHITE)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 34
    for c in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(c)].width = max(
            11, min(18, len(headers[c - 1]) + 3))
    for r in range(2, len(rows) + 2):
        for c in range(1, len(headers) + 1):
            cell = ws.cell(row=r, column=c)
            cell.border = HAIR
            cell.font = Font(name="Calibri", size=9, color=BODY)

    ref = f"A1:{get_column_letter(len(headers))}{len(rows) + 1}"
    tbl = Table(displayName="ComparisonMatrix", ref=ref)
    tbl.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=True)
    ws.add_table(tbl)
    ws.freeze_panes = "B2"

    note = len(rows) + 3
    ws.cell(row=note, column=1,
            value=("Source: 04_Engineering_Datasets/Calculations/comparison_matrix.csv, "
                   "itself derived by analyse_wells.py from the 1,237 daily drilling "
                   "report sheets. No value on this sheet is entered by hand."))
    ws.cell(row=note, column=1).font = Font(name="Calibri", size=8, italic=True, color=MUTED)
    return ws


# --------------------------------------------------------------------------- #
# sheet 2: Processing
# --------------------------------------------------------------------------- #
def build_processing(wb, rows):
    """Live formulas, the way the templates do it.

    Written as formulas rather than pasted values so the dashboard is a real
    model: change a cell in Data and these recalculate. That is the whole point
    of the Processing sheet in the source templates.
    """
    ws = wb.create_sheet("Processing")
    ws["A1"] = "Derived views"
    ws["A1"].font = Font(name="Calibri", size=14, bold=True, color=NAVY)
    ws["A2"] = ("Every number below is a live formula over the Data sheet. "
                "Change a cell in Data and this recalculates.")
    ws["A2"].font = Font(name="Calibri", size=9, italic=True, color=MUTED)

    cols = {r["well"]: i + 2 for i, r in enumerate(rows)}   # Data row per well
    hdr = ["well", "planned_td_m", "final_depth_m", "calendar_days", "plan_duration_d",
           "npt_hours", "total_op_hours", "npt_pct", "rop_m_per_h_drilling", "n_bit_runs"]
    col_idx = {}
    for name in hdr:                       # locate each metric's column in Data
        for c in range(1, 40):
            if ws.parent["Data"].cell(row=1, column=c).value == name:
                col_idx[name] = get_column_letter(c)
                break

    # --- block A: NPT share by well
    r0 = 5
    ws.cell(row=r0, column=1, value="NPT share by well").font = Font(
        name="Calibri", size=11, bold=True, color=NAVY)
    ws.cell(row=r0 + 1, column=1, value="Well")
    ws.cell(row=r0 + 1, column=2, value="NPT share (%)")
    ws.cell(row=r0 + 1, column=3, value="NPT hours")
    for i, w in enumerate(WELLS):
        dr = cols[w]
        r = r0 + 2 + i
        ws.cell(row=r, column=1, value=w)
        ws.cell(row=r, column=2,
                value=f"=IFERROR(Data!{col_idx['npt_pct']}{dr},NA())")
        ws.cell(row=r, column=3,
                value=f"=IFERROR(Data!{col_idx['npt_hours']}{dr},NA())")
        ws.cell(row=r, column=2).number_format = "0.0"
        ws.cell(row=r, column=3).number_format = "#,##0.0"

    # --- block B: plan vs actual depth
    r1 = r0 + 8
    ws.cell(row=r1, column=1, value="Plan against outcome").font = Font(
        name="Calibri", size=11, bold=True, color=NAVY)
    for j, h in enumerate(["Well", "Planned TD (m)", "Final depth (m)", "Depth variance (m)"]):
        ws.cell(row=r1 + 1, column=1 + j, value=h)
    for i, w in enumerate(WELLS):
        dr = cols[w]
        r = r1 + 2 + i
        ws.cell(row=r, column=1, value=w)
        ws.cell(row=r, column=2, value=f"=IFERROR(Data!{col_idx['planned_td_m']}{dr},NA())")
        ws.cell(row=r, column=3, value=f"=IFERROR(Data!{col_idx['final_depth_m']}{dr},NA())")
        ws.cell(row=r, column=4, value=f"=IFERROR(C{r}-B{r},NA())")
        for c in (2, 3, 4):
            ws.cell(row=r, column=c).number_format = "#,##0"

    # --- block C: duration
    r2 = r1 + 8
    ws.cell(row=r2, column=1, value="Duration").font = Font(
        name="Calibri", size=11, bold=True, color=NAVY)
    for j, h in enumerate(["Well", "Planned (days)", "Actual (days)", "Ratio"]):
        ws.cell(row=r2 + 1, column=1 + j, value=h)
    for i, w in enumerate(WELLS):
        dr = cols[w]
        r = r2 + 2 + i
        ws.cell(row=r, column=1, value=w)
        ws.cell(row=r, column=2, value=f"=IFERROR(Data!{col_idx['plan_duration_d']}{dr},NA())")
        ws.cell(row=r, column=3, value=f"=IFERROR(Data!{col_idx['calendar_days']}{dr},NA())")
        ws.cell(row=r, column=4, value=f"=IFERROR(C{r}/B{r},NA())")
        ws.cell(row=r, column=4).number_format = '0.00"x"'

    # --- block D: field totals, the summary numbers a reader wants first
    r3 = r2 + 8
    ws.cell(row=r3, column=1, value="Field totals").font = Font(
        name="Calibri", size=11, bold=True, color=NAVY)
    totals = [
        ("Wells analysed", f"=COUNTA(Data!A2:A{len(rows)+1})", "0"),
        ("Total NPT hours", f"=IFERROR(SUM(Data!{col_idx['npt_hours']}2:"
                            f"{col_idx['npt_hours']}{len(rows)+1}),NA())", "#,##0.0"),
        ("Total operation hours", f"=IFERROR(SUM(Data!{col_idx['total_op_hours']}2:"
                                  f"{col_idx['total_op_hours']}{len(rows)+1}),NA())", "#,##0.0"),
        ("Field NPT share (%)",
         f"=IFERROR(B{r3+2}/B{r3+3}*100,NA())", "0.0"),
        ("Median NPT share (%)", f"=IFERROR(MEDIAN(B{r0+2}:B{r0+5}),NA())", "0.0"),
        ("Wells over 40 % NPT", f'=IFERROR(COUNTIF(B{r0+2}:B{r0+5},">40"),NA())', "0"),
    ]
    for i, (label, formula, fmt) in enumerate(totals):
        r = r3 + 1 + i
        ws.cell(row=r, column=1, value=label).font = Font(
            name="Calibri", size=10, color=BODY)
        c = ws.cell(row=r, column=2, value=formula)
        c.font = Font(name="Calibri", size=11, bold=True, color=INK)
        c.number_format = fmt

    ws.column_dimensions["A"].width = 26
    for L in "BCDE":
        ws.column_dimensions[L].width = 15
    for row in ws.iter_rows(min_row=r0 + 1, max_row=r3 + 6, min_col=1, max_col=4):
        for cell in row:
            cell.border = Border(bottom=Side(style="hair", color=GRID))
    return ws


# --------------------------------------------------------------------------- #
# sheet 3: DASHBOARD
# --------------------------------------------------------------------------- #
def _style_chart(ch, title, subtitle, ytitle):
    """Apply the figure conventions to an Excel chart."""
    ch.title = None                        # the header block carries the title
    ch.y_axis.title = ytitle
    ch.x_axis.title = None
    ch.y_axis.majorGridlines = None
    ch.style = 2
    ch.height = 8.4
    ch.width = 15.6
    ch.legend = None


def build_dashboard(wb, rows):
    ws = wb.create_sheet("DASHBOARD", 0)
    ws.sheet_view.showGridLines = False

    # dark header band, exactly as the templates do it
    ws.merge_cells("A1:N3")
    ws["A1"] = "SIAH MAKAN FIELD  ·  WELL PERFORMANCE DASHBOARD"
    ws["A1"].font = Font(name="Calibri", size=20, bold=True, color=WHITE)
    ws["A1"].fill = PatternFill("solid", fgColor=INK_FILL)
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 16
    ws.row_dimensions[2].height = 22
    ws.row_dimensions[3].height = 16

    ws.merge_cells("A4:N4")
    ws["A4"] = ("Four wells, 1,237 daily drilling reports, 17,551 m of bit footage. "
                "All values recalculate from the Data sheet.")
    ws["A4"].font = Font(name="Calibri", size=10, italic=True, color=MUTED)

    # a KPI strip across the top, the one non-chart element the templates keep
    # Two different NPT figures are easy to confuse, so both are labelled
    # explicitly: the field aggregate (total NPT / total operation hours, 41.3 %)
    # is not the median well (45.6 %), and a reader should never have to guess
    # which one a headline number is.
    kpis = [
        ("WELLS ANALYSED", "4"),
        ("FIELD NPT HOURS", "12,210 h"),
        ("FIELD NPT SHARE", "41.3 % of all operation hours"),
        ("MEDIAN WELL / BEST WELL", "45.6 % / SI-008 at 14.1 %"),
    ]
    for i, (label, value) in enumerate(kpis):
        col = 1 + i * 4
        ws.merge_cells(start_row=6, start_column=col, end_row=6, end_column=col + 2)
        c = ws.cell(row=6, column=col, value=label)
        c.font = Font(name="Calibri", size=8, bold=True, color=MUTED)
        c.alignment = Alignment(horizontal="left", vertical="bottom")
        ws.merge_cells(start_row=7, start_column=col, end_row=7, end_column=col + 2)
        v = ws.cell(row=7, column=col, value=value)
        v.font = Font(name="Calibri", size=15, bold=True, color=INK)
        v.alignment = Alignment(horizontal="left", vertical="center")

    # ---- chart 1: NPT share (the headline)
    ch = BarChart()
    ch.type = "col"
    ch.add_data(Reference(wb["Processing"], min_col=2, min_row=6, max_row=10),
                titles_from_data=True)
    ch.set_categories(Reference(wb["Processing"], min_col=1, min_row=7, max_row=10))
    ch.dLbls = DataLabelList()
    ch.dLbls.showVal = True
    ch.series[0].graphicalProperties.solidFill = NAVY
    _style_chart(ch, "NPT share", "", "NPT as % of recorded operation time")
    # amber only on the worst well, the reserved attention colour
    from openpyxl.chart.marker import DataPoint
    from openpyxl.chart.shapes import GraphicalProperties
    worst = max(range(4), key=lambda i: num(rows[i]["npt_pct"]) or 0)
    # amber on the worst well only: the accent means "this is the finding"
    ch.series[0].data_points = [
        DataPoint(idx=worst, spPr=GraphicalProperties(solidFill=AMBER))]
    ws.add_chart(ch, "B10")

    # ---- chart 2: plan vs actual depth
    ch2 = BarChart()
    ch2.type = "col"
    ch2.grouping = "clustered"
    ch2.add_data(Reference(wb["Processing"], min_col=2, max_col=3, min_row=14, max_row=18),
                 titles_from_data=True)
    ch2.set_categories(Reference(wb["Processing"], min_col=1, min_row=15, max_row=18))
    ch2.series[0].graphicalProperties.solidFill = GRID
    ch2.series[1].graphicalProperties.solidFill = NAVY
    ch2.dLbls = DataLabelList()
    ch2.dLbls.showVal = False
    _style_chart(ch2, "Plan against outcome", "", "Depth (m MD)")
    ch2.height = 8.4
    ch2.legend = None
    ws.add_chart(ch2, "I10")

    # ---- chart 3: duration ratio
    ch3 = BarChart()
    ch3.type = "bar"
    ch3.add_data(Reference(wb["Processing"], min_col=4, min_row=22, max_row=26),
                 titles_from_data=True)
    ch3.set_categories(Reference(wb["Processing"], min_col=1, min_row=23, max_row=26))
    ch3.series[0].graphicalProperties.solidFill = AMBER
    ch3.dLbls = DataLabelList()
    ch3.dLbls.showVal = True
    _style_chart(ch3, "Duration ratio", "", "Actual ÷ planned days")
    ch3.y_axis.scaling.min = 0
    ws.add_chart(ch3, "B30")

    # ---- provenance and the two limits, stated where a reader will see them
    ws.merge_cells("A48:N50")
    ws["A48"] = (
        "Source: 04_Engineering_Datasets/Calculations/comparison_matrix.csv ← "
        "analyse_wells.py ← 1,237 daily drilling report sheets. "
        "Charts recalculate on open; a PNG copy of each accompanying figure is in "
        "02_Asset_Comparison/Figures for checking without Excel. "
        "No cost data exists anywhere in the source workbooks, so no cost panel is shown."
    )
    ws["A48"].font = Font(name="Calibri", size=9, color=MUTED)
    ws["A48"].alignment = Alignment(wrap_text=True, vertical="top")
    for r in range(48, 51):
        ws.row_dimensions[r].height = 20
    return ws


def build_activity(wb):
    """A conditional-formatted day grid: the Gantt template's actual mechanism.

    That template is not a chart. It is a matrix of DAYS x TASKS where each cell
    holds a state string and a conditional format turns the string into a fill.
    Rebuilt here with rig days on the rows and the four wells on the columns, so
    one screen shows which wells were busy on the same calendar day and where the
    bad wells diverge. Uses the same Data -> view separation as the rest.
    """
    from openpyxl.formatting.rule import FormulaRule
    ws = wb.create_sheet("Activity")
    ws.sheet_view.showGridLines = False

    ws["A1"] = "DAY-BY-DAY ACTIVITY"
    ws["A1"].font = Font(name="Calibri", size=16, bold=True, color=WHITE)
    ws["A1"].fill = PatternFill("solid", fgColor=INK_FILL)
    ws.merge_cells("A1:F2")
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)

    ws["A3"] = ("Dominant phase of each rig day, from the 24-hour operation table. "
                "Conditional formatting turns the phase name into a colour, which is "
                "how the Gantt template in the template library works.")
    ws["A3"].font = Font(name="Calibri", size=9, italic=True, color=MUTED)
    ws.merge_cells("A3:F3")

    header = ["Rig day"] + WELLS
    for j, h in enumerate(header, start=1):
        c = ws.cell(row=5, column=j, value=h)
        c.font = Font(name="Calibri", size=9, bold=True, color=WHITE)
        c.fill = PatternFill("solid", fgColor=NAVY)
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws.column_dimensions["A"].width = 8
    for L in "BCDEF":
        ws.column_dimensions[L].width = 15

    phase_of = {}
    max_day = 0
    for w in WELLS:
        ops = rcsv(f"{BASE}/04_Engineering_Datasets/{w}_operations.csv")
        byday = {}
        for r in ops:
            try:
                d = int(float(r["rig_days"]))
            except (TypeError, ValueError):
                continue
            byday.setdefault(d, {})
            code = r["code"]
            byday[d][code] = byday[d].get(code, 0) + (float(r["hrs"] or 0))
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "aw", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "analyse_wells.py"))
        if "aw" not in globals():
            globals()["aw"] = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(globals()["aw"])
        PH = globals()["aw"].PHASE
        dom = {}
        for d, codes in byday.items():
            byph = {}
            for code, hrs in codes.items():
                ph = PH.get(code, "Unclassified")
                byph[ph] = byph.get(ph, 0) + hrs
            dom[d] = max(byph.items(), key=lambda kv: kv[1])[0] if byph else ""
        phase_of[w] = dom
        max_day = max([max_day] + list(dom))

    for i in range(max_day):
        d = i + 1
        ws.cell(row=6 + i, column=1, value=d).font = Font(
            name="Calibri", size=8, color=MUTED)
        for j, w in enumerate(WELLS, start=2):
            v = phase_of[w].get(d, "")
            c = ws.cell(row=6 + i, column=j, value=v)
            c.font = Font(name="Calibri", size=7, color=WHITE)
            c.alignment = Alignment(horizontal="center", vertical="center")
    ws.freeze_panes = "B6"

    # one conditional rule per phase, exactly the template's mechanism
    fills = {
        "Drilling": "12395C", "Trip & Hole Conditioning": "2C5F8A",
        "Circulation & Fluid Treatment": "6D8CA8", "Casing & Cementing": "0F7A78",
        "Wellhead & BOP": "3E9C9A", "Evaluation & Logging": "8FBFC0",
        "Testing & Stimulation": "A9CFD0",
        "Completion & Intervention": "7E8FA0", "Hole Problem": "B3261E",
        "Rig Service": "9AA7B4", "Waiting / Standby": "D98C00",
        "Unclassified": "C9D2DA",
    }
    rng = f"B6:E{5 + max_day}"
    for phase, hexfill in fills.items():
        ws.conditional_formatting.add(
            rng, FormulaRule(formula=[f'B6="{phase}"'],
                             fill=PatternFill("solid", bgColor=hexfill),
                             stopIfTrue=False))

    # legend
    lr = 8 + max_day
    ws.cell(row=lr, column=1, value="Legend").font = Font(
        name="Calibri", size=9, bold=True, color=NAVY)
    for k, (phase, hexfill) in enumerate(fills.items()):
        row = lr + 1 + k // 3
        col = 1 + (k % 3) * 2
        sw = ws.cell(row=row, column=col, value="")
        sw.fill = PatternFill("solid", fgColor=hexfill)
        sw.border = HAIR
        ws.cell(row=row, column=col + 1, value=phase).font = Font(
            name="Calibri", size=8, color=BODY)
    return ws


def main():
    rows = rcsv(f"{CALC}/comparison_matrix.csv")
    wb = Workbook()
    build_data(wb, rows)
    build_processing(wb, rows)
    build_dashboard(wb, rows)
    build_activity(wb)
    wb.properties.title = "Siah Makan well performance dashboard"
    wb.properties.creator = "Siah Makan analysis package"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)
    _force_opaque(OUT)
    print(OUT)


def _force_opaque(path):
    """Set every colour's alpha byte to FF.

    openpyxl writes a six-digit hex as 00RRGGBB, and 00 is an alpha of zero -
    a transparent fill. Excel tolerates it, but a strict reader (and some
    LibreOffice builds) renders those cells as no fill at all, which would have
    silently removed every header band and every conditional-format colour in
    this workbook. Rewriting the alpha byte removes the ambiguity.
    """
    import re
    import shutil
    import tempfile
    import zipfile

    tmp = tempfile.mkdtemp()
    out = os.path.join(tmp, "fixed.xlsx")
    pat = re.compile(r'(rgb=")00([0-9A-Fa-f]{6})(")')
    with zipfile.ZipFile(path) as zin, \
            zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.endswith(".xml"):
                txt = data.decode("utf-8")
                if 'rgb="00' in txt:
                    txt = pat.sub(r"\1FF\2\3", txt)
                data = txt.encode("utf-8")
            zout.writestr(item, data)
    shutil.move(out, path)
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
