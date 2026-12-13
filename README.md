# ITC Limited: Equity Valuation & Financial Modeling

End-to-end valuation of **ITC Ltd (NSE: ITC)**: five-year financial analysis, a WACC build-up, a three-scenario FCFF DCF, sensitivity analysis, a Monte Carlo simulation and a reverse DCF. The Excel model has live formulas; the Python model reproduces it exactly.

> Educational project. Not investment advice.

## Headline results (price INR 302.15, 4 Dec 2026)

| Scenario | Value / share | vs price |
|---|---|---|
| Bear (25%) | INR 232 | -23% |
| Base (50%) | INR 293 | -3% |
| Bull (25%) | INR 336 | +11% |
| **Probability-weighted** | **INR 288** | **-5%** |

- WACC 10.3%, terminal growth 5.0%. Terminal value is ~80% of base-case EV.
- Monte Carlo (10,000 runs): P10-P90 of INR 242-366, median INR 293, **42% of runs exceed the current price**.
- Reverse DCF: the market price needs about **+0.8 pp** extra revenue growth every year over my base case, so the stock looks roughly fairly valued rather than clearly mispriced.
- Run-rate history: FY22-26 sales CAGR 6.8%, EPS CAGR 7.5%.

## Key findings

1. **Cigarettes drive the story.** After the 2026 cigarette tax increase, Q2 FY27 consolidated EBITDA fell about 16% and net profit about 18% year on year, while net revenue rose about 5%. Margins compressed from ~34.6% (FY26) to ~27.6% in Q2 FY27.
2. **Non-cigarette segments are growing** (FMCG-Others, paper and packaging, hotels), but cigarettes still contribute most segment profit, so the recovery path of cigarette margins is the main valuation lever.
3. **FY25 is an outlier.** Net margin (46%) and ROE (50%) include a one-off; use FY22-24 and FY26 for run-rate analysis.
4. **Valuation compressed** from 24.5x P/E (FY24) to 17.4x (FY26), reflecting the earnings reset.

## Method

- **Historicals:** 5-year sales, margins, EPS, DPS, P/E, EV/EBITDA, P/B, ROE, ROCE (from the ITC one-page profile built from Screener.in, Equitymaster and annual reports).
- **WACC:** CAPM cost of equity (Rf 6.5%, ERP 5.5%, beta 0.70) blended with after-tax cost of debt at market-value weights.
- **DCF:** FY27E-FY31E FCFF = NOPAT + D&A - capex - change in NWC; Gordon-growth terminal value; end-of-year discounting; EV-to-equity bridge (debt, minority interest, cash).
- **Scenarios:** Bear / Base / Bull on revenue growth and EBITDA margin recovery.
- **Monte Carlo:** random shocks to growth (sd 1.5 pp), margin (sd 1.5 pp), WACC (sd 0.6 pp) and terminal growth (sd 0.5 pp).
- **Reverse DCF:** solves for the growth shift that equates DCF value to market price.

## Repository

```
itc_valuation.py          # model: DCF, scenarios, sensitivity, Monte Carlo, reverse DCF, charts
build_excel.py            # builds ITC_Valuation_Model.xlsx with live formulas
ITC_Valuation_Model.xlsx  # Summary, Assumptions, Historical, DCF_Bear/Base/Bull, Sensitivity
data/                     # historical ratios (CSV)
outputs/                  # charts (PNG), summary.json, projections, sensitivity
```

```bash
pip install -r requirements.txt
python itc_valuation.py     # regenerates outputs/
python build_excel.py       # regenerates the workbook (open in Excel to calculate)
```

Colour code in Excel: blue = input, black = formula, green = cross-sheet link.

## Data sources and limitations

- Historical figures and the capital structure come from the ITC one-page profile (Screener.in, Equitymaster, annual reports). Q2 FY27 results and share price come from press reports and exchange data (Business Standard, Geojit, Value Research, BusinessToday). **Re-verify against ITC's filings at itcportal.com before publishing.**
- Forecast drivers, WACC inputs (risk-free rate, ERP, beta), capex and NWC ratios are **my assumptions**, not company guidance. Check the current 10Y G-sec yield and regress beta against the Nifty.
- **Treasury investments are not included** in cash (the profile only shows ~INR 3,009 cr). ITC holds sizeable treasury investments; adding them from the annual report into `A["treasury"]` would raise value per share. This is the biggest open item.
- Valuation is as of the start of FY27 with end-of-year discounting (conservative); no stub-period adjustment.
- Consolidated vs standalone figures differ across news sources; the model uses consolidated net revenue.

## Possible extensions

Peer comps (HUL, Nestle India, Dabur, Godfrey Phillips), segment-wise sum-of-the-parts (cigarettes, FMCG, hotels, agri, paper), DuPont ROE analysis from the balance sheet, dividend discount model.

## Author

**Tushar Kumar** [LinkedIn](https://www.linkedin.com/in/tusharr-kumarr/)


## License

Released under the [MIT License](LICENSE).
