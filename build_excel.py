"""Builds ITC_Valuation_Model.xlsx with live formulas (inputs blue, formulas black,
cross-sheet links green). Imports assumptions from itc_valuation.py so both stay in sync.
Run: python build_excel.py   (then recalc in Excel/LibreOffice)"""
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from itc_valuation import A, BASE_REV, HIST, PROB, SCEN, YEARS

F = "Arial"
BLUE, BLACK, GREEN = Font(name=F, color="0000FF"), Font(name=F), Font(name=F, color="008000")
BOLD = Font(name=F, bold=True)
HDR = PatternFill("solid", fgColor="0B2A6F")
WH = Font(name=F, bold=True, color="FFFFFF")
NUM, PCT, DEC, MULT = '#,##0;(#,##0);-', '0.0%', '0.00', '0.0"x"'
wb = Workbook()


def put(ws, ref, v, font=BLACK, fmt=None):
    c = ws[ref]; c.value = v; c.font = font
    if fmt: c.number_format = fmt
    return c


def header(ws, row, labels, start="A"):
    for i, l in enumerate(labels):
        c = ws.cell(row=row, column=ord(start) - 64 + i, value=l)
        c.font, c.fill, c.alignment = WH, HDR, Alignment(horizontal="center")


# ------------------------------------------------------------ Assumptions
ws = wb.active; ws.title = "Assumptions"
put(ws, "A1", "ITC Limited - Valuation Assumptions (INR crore)", Font(name=F, bold=True, size=14))
put(ws, "A2", "Blue = input. Source notes in column C. Revenue is net of excise duty.", Font(name=F, italic=True))
inputs = [
    ("Share price (INR)", A["price"], DEC, "NSE close 4-Dec-2026 (Geojit/Value Research) - update"),
    ("Shares outstanding (cr)", A["shares"], NUM, "ITC one-page profile"),
    ("Cash & equivalents", A["cash"], NUM, "ITC one-page profile"),
    ("Total debt", A["debt"], NUM, "ITC one-page profile"),
    ("Minority interest", A["mi"], NUM, "ITC one-page profile"),
    ("Treasury investments (not in cash)", A["treasury"], NUM, "LEFT AT 0 - fill from annual report; raises value if added"),
    ("Risk-free rate", A["rf"], PCT, "Assumption: ~10Y G-sec, verify current yield"),
    ("Equity risk premium", A["erp"], PCT, "Assumption"),
    ("Beta", A["beta"], DEC, "Assumption: low-beta defensive FMCG, verify vs. Nifty regression"),
    ("Pre-tax cost of debt", A["kd"], PCT, "Assumption"),
    ("Tax rate", A["tax"], PCT, "Assumption: new-regime corporate rate incl. surcharge/cess"),
    ("Terminal growth", A["g"], PCT, "Assumption: below long-run nominal GDP"),
    ("D&A % of sales", A["da"], PCT, "FY26 EBITDA margin less EBIT margin (profile)"),
    ("Capex % of sales", A["capex"], PCT, "Assumption: consistent with ~Rs 20,000 cr capex plan in press"),
    ("NWC % of incremental sales", A["nwc"], PCT, "Assumption"),
    ("FY26 net revenue", BASE_REV, NUM, "ITC one-page profile"),
]
for i, (lab, v, fmt, note) in enumerate(inputs, 4):
    put(ws, f"A{i}", lab); put(ws, f"B{i}", v, BLUE, fmt); put(ws, f"C{i}", note, Font(name=F, italic=True))
ws["B9"].fill = PatternFill("solid", fgColor="FFFF00")  # key open item
put(ws, "A21", "Cost of equity", BOLD); put(ws, "B21", "=B10+B12*B11", BLACK, PCT)
put(ws, "A22", "Market cap", BOLD); put(ws, "B22", "=B4*B5", BLACK, NUM)
put(ws, "A23", "WACC", BOLD)
put(ws, "B23", "=B21*B22/(B22+B7)+B13*(1-B14)*B7/(B22+B7)", BLACK, '0.00%')
header(ws, 26, ["Scenario drivers", "FY27E", "FY28E", "FY29E", "FY30E", "FY31E"])
r = 27
for key, lab in (("growth", "growth"), ("margin", "EBITDA margin")):
    for sc in ("Bear", "Base", "Bull"):
        put(ws, f"A{r}", f"{sc} - {lab}")
        for j, v in enumerate(SCEN[sc][key]):
            put(ws, f"{'BCDEF'[j]}{r}", v, BLUE, PCT)
        r += 1
GROW = {"Bear": 27, "Base": 28, "Bull": 29}
MARG = {"Bear": 30, "Base": 31, "Bull": 32}
for col, w in zip("ABC", (36, 14, 70)):
    ws.column_dimensions[col].width = w

# -------------------------------------------------------------- Historical
hs = wb.create_sheet("Historical")
put(hs, "A1", "ITC - 5-year financial history (INR cr)", Font(name=F, bold=True, size=14))
header(hs, 3, ["Metric"] + YEARS + ["CAGR / Avg"])
cols = "BCDEF"
for i, (m, fmt) in enumerate([("Sales", NUM), ("EBITDA margin %", DEC), ("EBIT margin %", DEC),
                              ("Net margin %", DEC), ("EPS", DEC), ("DPS", DEC), ("P/E", DEC),
                              ("EV/EBITDA", DEC), ("P/B", DEC), ("ROE %", DEC), ("ROCE %", DEC)], 4):
    put(hs, f"A{i}", m)
    for j, y in enumerate(YEARS):
        put(hs, f"{cols[j]}{i}", float(HIST.loc[y, m]), BLUE, fmt)
put(hs, "G4", "=(F4/B4)^(1/4)-1", BLACK, PCT); put(hs, "G8", "=(F8/B8)^(1/4)-1", BLACK, PCT)
put(hs, "A16", "Derived (formulas)", BOLD)
der = [("Sales growth %", lambda c, p: f"=({c}4/{p}4-1)*100", DEC),
       ("EBITDA", lambda c, p: f"={c}4*{c}5/100", NUM),
       ("Net profit", lambda c, p: f"={c}4*{c}7/100", NUM),
       ("Dividend payout %", lambda c, p: f"={c}9/{c}8*100", DEC)]
for k, (lab, fn, fmt) in enumerate(der, 17):
    put(hs, f"A{k}", lab)
    for j in range(5):
        if lab == "Sales growth %" and j == 0:
            continue
        put(hs, f"{cols[j]}{k}", fn(cols[j], cols[j - 1] if j else "B"), BLACK, fmt)
put(hs, "A22", "Note: FY25 net margin/EPS/ROE are inflated by a one-off (ITC Hotels demerger); verify in the FY25 annual report. "
               "Use FY22-24 and FY26 for run-rate analysis.", Font(name=F, italic=True))
hs.column_dimensions["A"].width = 24

# ------------------------------------------------------------- DCF sheets
def build_dcf(sc):
    d = wb.create_sheet(f"DCF_{sc}")
    put(d, "A1", f"ITC - FCFF DCF, {sc} case (INR cr)", Font(name=F, bold=True, size=14))
    header(d, 3, ["", "FY26A", "FY27E", "FY28E", "FY29E", "FY30E", "FY31E"])
    labels = {4: "Period (t)", 5: "Revenue growth", 6: "Net revenue", 7: "EBITDA margin", 8: "EBITDA",
              9: "D&A", 10: "EBIT", 11: "Tax on EBIT", 12: "NOPAT", 13: "Add: D&A", 14: "Less: capex",
              15: "Less: change in NWC", 16: "Free cash flow (FCFF)", 17: "Discount factor", 18: "PV of FCFF"}
    for r_, l in labels.items():
        put(d, f"A{r_}", l, BOLD if r_ in (6, 16) else BLACK)
    put(d, "B4", 0); put(d, "B6", "=Assumptions!B19", GREEN, NUM)
    for j, c in enumerate("CDEFG"):
        p, ac = "BCDEF"[j], "BCDEF"[j]
        put(d, f"{c}4", j + 1)
        put(d, f"{c}5", f"=Assumptions!{ac}{GROW[sc]}", GREEN, PCT)
        put(d, f"{c}6", f"={p}6*(1+{c}5)", BLACK, NUM)
        put(d, f"{c}7", f"=Assumptions!{ac}{MARG[sc]}", GREEN, PCT)
        put(d, f"{c}8", f"={c}6*{c}7", BLACK, NUM)
        put(d, f"{c}9", f"={c}6*Assumptions!$B$16", BLACK, NUM)
        put(d, f"{c}10", f"={c}8-{c}9", BLACK, NUM)
        put(d, f"{c}11", f"={c}10*Assumptions!$B$14", BLACK, NUM)
        put(d, f"{c}12", f"={c}10-{c}11", BLACK, NUM)
        put(d, f"{c}13", f"={c}9", BLACK, NUM)
        put(d, f"{c}14", f"=-{c}6*Assumptions!$B$17", BLACK, NUM)
        put(d, f"{c}15", f"=-({c}6-{p}6)*Assumptions!$B$18", BLACK, NUM)
        put(d, f"{c}16", f"={c}12+{c}13+{c}14+{c}15", BOLD, NUM)
        put(d, f"{c}17", f"=1/(1+Assumptions!$B$23)^{c}4", BLACK, '0.000')
        put(d, f"{c}18", f"={c}16*{c}17", BLACK, NUM)
    val = [(20, "Sum of PV (FY27-31)", "=SUM(C18:G18)", NUM),
           (21, "Terminal value (Gordon)", "=G16*(1+Assumptions!B15)/(Assumptions!B23-Assumptions!B15)", NUM),
           (22, "PV of terminal value", "=B21*G17", NUM),
           (23, "Enterprise value", "=B20+B22", NUM),
           (24, "Less: debt", "=-Assumptions!B7", NUM), (25, "Less: minority interest", "=-Assumptions!B8", NUM),
           (26, "Add: cash", "=Assumptions!B6", NUM), (27, "Add: treasury investments", "=Assumptions!B9", NUM),
           (28, "Equity value", "=SUM(B23:B27)", NUM),
           (29, "Value per share (INR)", "=B28/Assumptions!B5", DEC),
           (30, "Current price (INR)", "=Assumptions!B4", DEC),
           (31, "Upside / (downside)", "=B29/B30-1", PCT),
           (32, "Terminal value % of EV", "=B22/B23", PCT),
           (33, "Implied terminal EV/EBITDA", "=B21/G8", MULT)]
    for r_, l, f, fmt in val:
        put(d, f"A{r_}", l, BOLD if r_ in (23, 28, 29) else BLACK); put(d, f"B{r_}", f, BOLD if r_ in (23, 28, 29) else BLACK, fmt)
    d.column_dimensions["A"].width = 30
    for c in "BCDEFG": d.column_dimensions[c].width = 12


for sc in SCEN:
    build_dcf(sc)

# ------------------------------------------------------------ Sensitivity
s = wb.create_sheet("Sensitivity")
put(s, "A1", "Base case value per share (INR): WACC (rows) vs terminal growth (cols)", Font(name=F, bold=True, size=14))
gs = [0.04, 0.045, 0.05, 0.055, 0.06]
ws_ = [0.09, 0.095, 0.10, 0.105, 0.11, 0.115, 0.12]
put(s, "A5", "WACC \\ g", BOLD)
for j, g in enumerate(gs): put(s, f"{'BCDEF'[j]}5", g, BLUE, PCT)
for i, w in enumerate(ws_, 6):
    put(s, f"A{i}", w, BLUE, PCT)
    for j in range(5):
        c = "BCDEF"[j]
        put(s, f"{c}{i}",
            f"=(SUMPRODUCT(DCF_Base!$C$16:$G$16/(1+$A{i})^DCF_Base!$C$4:$G$4)"
            f"+DCF_Base!$G$16*(1+{c}$5)/($A{i}-{c}$5)/(1+$A{i})^5"
            f"-Assumptions!$B$7-Assumptions!$B$8+Assumptions!$B$6+Assumptions!$B$9)/Assumptions!$B$5",
            GREEN, '0')

# ---------------------------------------------------------------- Summary
m = wb.create_sheet("Summary", 0)
put(m, "A1", "ITC Limited - Valuation Summary", Font(name=F, bold=True, size=14))
header(m, 3, ["Scenario", "Probability", "Value/share (INR)", "Upside", "EV (INR cr)"])
for i, sc in enumerate(SCEN, 4):
    put(m, f"A{i}", sc); put(m, f"B{i}", PROB[sc], BLUE, PCT)
    put(m, f"C{i}", f"=DCF_{sc}!B29", GREEN, DEC); put(m, f"D{i}", f"=C{i}/Assumptions!$B$4-1", BLACK, PCT)
    put(m, f"E{i}", f"=DCF_{sc}!B23", GREEN, NUM)
put(m, "A7", "Probability-weighted", BOLD); put(m, "B7", "=SUM(B4:B6)", BLACK, PCT)
put(m, "C7", "=SUMPRODUCT(B4:B6,C4:C6)", BOLD, DEC); put(m, "D7", "=C7/Assumptions!B4-1", BOLD, PCT)
put(m, "A9", "Market snapshot at current price", BOLD)
snap = [("Market cap", "=Assumptions!B22", NUM),
        ("Enterprise value", "=Assumptions!B22+Assumptions!B7+Assumptions!B8-Assumptions!B6-Assumptions!B9", NUM),
        ("P/E on FY26 EPS", "=Assumptions!B4/Historical!F8", MULT),
        ("EV/EBITDA on FY26", "=B11/Historical!F18", MULT),
        ("Dividend yield (FY26 DPS)", "=Historical!F9/Assumptions!B4", PCT),
        ("WACC", "=Assumptions!B23", '0.00%')]
for i, (l, f, fmt) in enumerate(snap, 10):
    put(m, f"A{i}", l); put(m, f"B{i}", f, GREEN, fmt)
put(m, "A17", "Not investment advice. Educational project. Assumptions are the author's; see Assumptions sheet.",
    Font(name=F, italic=True))
m.column_dimensions["A"].width = 32
for c in "BCDE": m.column_dimensions[c].width = 18
wb.save("ITC_Valuation_Model.xlsx")
print("saved")
