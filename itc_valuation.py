"""ITC Limited - equity valuation model.

FCFF DCF, WACC build-up, Bear/Base/Bull scenarios, WACC x g sensitivity,
Monte Carlo simulation, reverse DCF and 5-year ratio analysis.

Run:  python itc_valuation.py
Money figures are INR crore unless stated. Revenue is NET of excise duty.
"""
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
OUT, DATA = ROOT / "outputs", ROOT / "data"

# ---------------------------------------------------------------- historical
# Source: ITC one-page profile (Screener.in, Equitymaster, annual reports).
YEARS = ["FY22", "FY23", "FY24", "FY25", "FY26"]
HIST = pd.DataFrame({
    "Sales": [60645, 70919, 67932, 75323, 78868],
    "Gross margin %": [49.65, 53.07, 54.58, 51.21, 47.79],
    "EBITDA margin %": [34.01, 36.24, 37.08, 34.29, 34.62],
    "EBIT margin %": [31.15, 33.69, 34.84, 32.11, 32.45],
    "Net margin %": [25.13, 27.06, 30.12, 46.13, 26.23],
    "EPS": [12.37, 15.44, 16.39, 27.77, 16.51],
    "DPS": [11.50, 15.50, 13.75, 14.35, 14.50],
    "P/E": [19.00, 23.28, 24.50, 14.76, 17.42],
    "EV/EBITDA": [13.83, 17.20, 19.63, 19.71, 13.18],
    "EV/Sales": [4.70, 6.24, 7.28, 6.76, 4.56],
    "P/B": [4.64, 6.46, 6.73, 7.32, 4.97],
    "ROE %": [24.41, 27.75, 27.46, 49.62, 28.53],
    "ROCE %": [33.73, 39.33, 37.43, 57.86, 38.73],
}, index=YEARS)

# ------------------------------------------------------------- assumptions
BASE_REV = 78868.0  # FY26 net revenue
A = dict(
    price=302.15,    # NSE close, 4-Dec-2026 (update before running)
    shares=1257.0,   # crore shares outstanding
    cash=3009.0, debt=2399.0, mi=366.0,  # from profile capital structure
    treasury=0.0,    # ITC's treasury investments are NOT in 'cash' above; fill from annual report
    rf=0.065, erp=0.055, beta=0.70, kd=0.075, tax=0.252, g=0.05,   # analyst assumptions
    da=0.022, capex=0.035, nwc=0.10,  # % of sales / % of incremental sales
)
SCEN = {
    "Bear": dict(growth=[.02, .05, .06, .06, .06], margin=[.275, .285, .295, .300, .300]),
    "Base": dict(growth=[.045, .08, .09, .09, .085], margin=[.285, .305, .320, .330, .335]),
    "Bull": dict(growth=[.06, .10, .11, .11, .10], margin=[.295, .325, .340, .350, .355]),
}
PROB = {"Bear": .25, "Base": .50, "Bull": .25}
# Broker targets seen in press (BusinessToday / Business Standard, Sep-Nov 2026)
TARGETS = {"Investec": 308, "JPMorgan": 310, "Jefferies": 350}


def wacc_calc(a=A):
    ke = a["rf"] + a["beta"] * a["erp"]
    e, d = a["price"] * a["shares"], a["debt"]
    return ke * e / (e + d) + a["kd"] * (1 - a["tax"]) * d / (e + d)


def dcf(scen="Base", a=A, wacc=None, g=None, dg=0.0, dm=0.0):
    """5-year FCFF DCF with Gordon-growth terminal value, end-of-year discounting."""
    w = wacc_calc(a) if wacc is None else wacc
    g = a["g"] if g is None else g
    s, rev, rows = SCEN[scen], BASE_REV, []
    for t, (gr, m) in enumerate(zip(s["growth"], s["margin"]), 1):
        new = rev * (1 + gr + dg)
        ebitda, da = new * (m + dm), new * a["da"]
        nopat = (ebitda - da) * (1 - a["tax"])
        fcf = nopat + da - new * a["capex"] - (new - rev) * a["nwc"]
        rows.append(dict(year=f"FY{26 + t}E", revenue=new, ebitda=ebitda, nopat=nopat,
                         fcf=fcf, pv=fcf / (1 + w) ** t))
        rev = new
    df = pd.DataFrame(rows).set_index("year")
    tv = df.fcf.iloc[-1] * (1 + g) / (w - g)
    pv_tv = tv / (1 + w) ** 5
    ev = df.pv.sum() + pv_tv
    eq = ev - a["debt"] - a["mi"] + a["cash"] + a["treasury"]
    return dict(table=df, wacc=w, ev=ev, equity=eq, per_share=eq / a["shares"],
                tv_share=pv_tv / ev, tv_multiple=tv / df.ebitda.iloc[-1])


def sensitivity(waccs=np.arange(.09, .1201, .005), gs=np.arange(.04, .0601, .005)):
    return pd.DataFrame([[dcf(wacc=w, g=g)["per_share"] for g in gs] for w in waccs],
                        index=[f"{w:.1%}" for w in waccs], columns=[f"{g:.1%}" for g in gs])


def monte_carlo(n=10_000, seed=42):
    rng = np.random.default_rng(seed)
    w0, out = wacc_calc(), []
    for _ in range(n):
        w = w0 + rng.normal(0, .006)
        g = min(rng.normal(.05, .005), w - .02)
        out.append(dcf(wacc=w, g=g, dg=rng.normal(0, .015), dm=rng.normal(0, .015))["per_share"])
    return np.array(out)


def reverse_dcf(price=None):
    """Revenue-growth shift (added to every year) that makes DCF value = market price."""
    price, lo, hi = price or A["price"], -.10, .20
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if dcf(dg=mid)["per_share"] < price else (lo, mid)
    return mid


def ratios():
    h = HIST.copy()
    h["EBITDA"] = h.Sales * h["EBITDA margin %"] / 100
    h["Net profit"] = h.Sales * h["Net margin %"] / 100
    h["Sales growth %"] = h.Sales.pct_change() * 100
    h["Payout %"] = h.DPS / h.EPS * 100
    return h.round(2)


# ------------------------------------------------------------------- charts
def charts(res, sens, mc):
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False,
                         "axes.spines.right": False})
    navy = "#0B2A6F"
    # 1 revenue + EBITDA margin, history + base projection
    b = res["Base"]["table"]
    labels = YEARS + list(b.index)
    rev = list(HIST.Sales) + list(b.revenue)
    mar = list(HIST["EBITDA margin %"]) + list(b.ebitda / b.revenue * 100)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(labels, rev, color=[navy] * 5 + ["#8DA2D6"] * 5)
    ax.set_ylabel("Net revenue (INR cr)")
    ax2 = ax.twinx()
    ax2.plot(labels, mar, color="#D62828", marker="o")
    ax2.set_ylabel("EBITDA margin (%)")
    ax2.spines["right"].set_visible(True)
    ax.set_title("ITC: revenue and EBITDA margin (FY22-26 actual, FY27-31 base case)")
    fig.tight_layout(); fig.savefig(OUT / "01_revenue_margin.png", dpi=160); plt.close(fig)
    # 2 sensitivity heatmap
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    im = ax.imshow(sens.values, cmap="RdYlGn", aspect="auto")
    ax.set_xticks(range(len(sens.columns)), sens.columns)
    ax.set_yticks(range(len(sens.index)), sens.index)
    for i in range(sens.shape[0]):
        for j in range(sens.shape[1]):
            ax.text(j, i, f"{sens.values[i, j]:.0f}", ha="center", va="center", fontsize=8)
    ax.set_xlabel("Terminal growth"); ax.set_ylabel("WACC")
    ax.set_title("Value per share (INR): WACC vs terminal growth")
    fig.tight_layout(); fig.savefig(OUT / "02_sensitivity.png", dpi=160); plt.close(fig)
    # 3 Monte Carlo
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.hist(mc, bins=60, color=navy, alpha=.85)
    ax.axvline(A["price"], color="#D62828", ls="--", label=f"Price {A['price']:.0f}")
    ax.axvline(np.median(mc), color="#F4A300", label=f"Median {np.median(mc):.0f}")
    ax.set_title("Monte Carlo: DCF value per share (10,000 runs)")
    ax.set_xlabel("INR per share"); ax.legend()
    fig.tight_layout(); fig.savefig(OUT / "03_monte_carlo.png", dpi=160); plt.close(fig)
    # 4 football field
    bars = {
        "52-week range": (252.8, 409.5),
        "Broker targets": (min(TARGETS.values()), max(TARGETS.values())),
        "Sensitivity grid": (sens.values.min(), sens.values.max()),
        "Monte Carlo P10-P90": tuple(np.percentile(mc, [10, 90])),
        "Bear to Bull DCF": (res["Bear"]["per_share"], res["Bull"]["per_share"]),
    }
    fig, ax = plt.subplots(figsize=(9, 4))
    for i, (k, (lo, hi)) in enumerate(bars.items()):
        ax.barh(i, hi - lo, left=lo, color=navy, height=.5)
        ax.text(lo + 2, i, f"{lo:.0f}", ha="left", va="center", fontsize=8, color="white")
        ax.text(hi - 2, i, f"{hi:.0f}", ha="right", va="center", fontsize=8, color="white")
    ax.set_yticks(range(len(bars)), list(bars))
    ax.axvline(A["price"], color="#D62828", ls="--", label=f"Price {A['price']:.0f}")
    ax.set_xlabel("INR per share"); ax.set_title("ITC valuation football field"); ax.legend()
    fig.tight_layout(); fig.savefig(OUT / "04_football_field.png", dpi=160); plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True); DATA.mkdir(exist_ok=True)
    res = {k: dcf(k) for k in SCEN}
    sens, mc = sensitivity(), monte_carlo()
    weighted = sum(PROB[k] * res[k]["per_share"] for k in SCEN)
    shift = reverse_dcf()
    ratios().to_csv(DATA / "itc_historical_ratios.csv")
    sens.round(1).to_csv(OUT / "sensitivity.csv")
    res["Base"]["table"].round(0).to_csv(OUT / "base_case_projection.csv")
    charts(res, sens, mc)
    summary = {
        "wacc": round(res["Base"]["wacc"], 4),
        "per_share": {k: round(v["per_share"], 1) for k, v in res.items()},
        "prob_weighted": round(weighted, 1),
        "price": A["price"],
        "upside_pct": round((weighted / A["price"] - 1) * 100, 1),
        "tv_share_of_ev_base": round(res["Base"]["tv_share"], 3),
        "implied_exit_ev_ebitda_base": round(res["Base"]["tv_multiple"], 1),
        "monte_carlo": {"p10": round(np.percentile(mc, 10), 1), "median": round(np.median(mc), 1),
                        "p90": round(np.percentile(mc, 90), 1),
                        "prob_above_price": round(float((mc > A["price"]).mean()), 3)},
        "reverse_dcf_growth_shift_pp": round(shift * 100, 2),
        "sales_cagr_fy22_26_pct": round(((HIST.Sales.iloc[-1] / HIST.Sales.iloc[0]) ** .25 - 1) * 100, 2),
        "eps_cagr_fy22_26_pct": round(((HIST.EPS.iloc[-1] / HIST.EPS.iloc[0]) ** .25 - 1) * 100, 2),
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
