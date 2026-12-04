"""Offline HTML report; all valuations are produced by the Decimal engine."""
from html import escape
from pathlib import Path

from .numeric import display


def render_report(path, results, scenarios, benchmark, demand):
    cells = lambda values: "".join(f"<td>{escape(str(v))}</td>" for v in values)
    rows = "".join("<tr>" + cells([v.bond_id, display(v.clean_per_100, 6),
                                  display(v.accrued_per_100, 6), display(v.dirty_per_100, 6),
                                  display(v.modified_duration, 4), display(v.dv01_amount, 6)]) + "</tr>"
                   for v in results)
    sections = []
    for index, result in enumerate(results):
        flows = "".join("<tr>" + cells([f.start, f.end, f.payment, display(f.coupon, 6),
                                       display(f.principal, 6), display(df, 10), display(pv, 6)]) + "</tr>"
                        for f, _, df, pv in result.cashflows)
        sections.append(f"<details><summary>{escape(result.bond_id)} <span>{len(result.cashflows)} future cash flows</span></summary>"
                        f"<div class='scroll'><table><thead><tr><th>Accrual start</th><th>Accrual end</th><th>Payment</th>"
                        f"<th>Coupon</th><th>Principal</th><th>Discount</th><th>Present value</th></tr></thead><tbody>{flows}</tbody></table></div></details>")
    prices = [s["clean_per_100"] for s in scenarios]
    low, high = min(prices), max(prices)
    points = " ".join(f"{70+(s['shift_bps']+200)*660/400:.2f},{260-float((s['clean_per_100']-low)/(high-low))*200:.2f}"
                      for s in scenarios)
    scenario_rows = "".join("<tr>" + cells([s["shift_bps"], display(s["clean_per_100"], 6)]) + "</tr>" for s in scenarios)
    stats = benchmark["workloads"]["warm_dynamic_full"]
    html = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PrecisionBond | Engineering demo</title><style>
:root{--ink:#142f35;--muted:#597075;--teal:#087c6c;--line:#d6e1df;--paper:#f5f7f4}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.55 system-ui,Arial,sans-serif}
header{background:#132f35;color:white;padding:38px max(6vw,24px)}.brand{font-size:13px;letter-spacing:2px;text-transform:uppercase;color:#93c9be}
h1{font-size:40px;letter-spacing:-1.6px;line-height:1.15;margin:18px 0 10px}header p{max-width:730px;color:#cedbd9}
main{max-width:1320px;margin:auto;padding:32px 6vw 60px}nav{display:flex;gap:24px;border-bottom:1px solid var(--line);padding-bottom:18px;flex-wrap:wrap}
a{color:var(--teal);text-underline-offset:4px}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:20px;margin:30px 0 40px}
.stat{border-left:2px solid var(--teal);padding-left:16px}.stat strong{display:block;font-size:28px;letter-spacing:-1px}.stat span,.muted{color:var(--muted);font-size:13px}
h2{font-size:23px;letter-spacing:-.5px;margin:0 0 8px}section{margin-bottom:38px}p{margin:6px 0 16px}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;white-space:nowrap;font-variant-numeric:tabular-nums}
td,th{padding:13px 15px;text-align:right;border-bottom:1px solid var(--line)}td:first-child,th:first-child{text-align:left}th{font-size:12px;color:var(--muted);font-weight:600;text-transform:uppercase;letter-spacing:.4px}
tbody tr:hover{background:#eaf0ec}.split{display:grid;grid-template-columns:1.5fr 1fr;gap:32px;align-items:start}.chart{background:white;border:1px solid var(--line);padding:16px}
svg{width:100%;height:auto}svg text{font:13px system-ui;fill:#597075}details{border-top:1px solid var(--line);background:#fff}details:last-child{border-bottom:1px solid var(--line)}summary{cursor:pointer;padding:18px 15px;font-weight:600}summary span{float:right;color:var(--muted);font-size:13px;font-weight:400}
.note{padding:20px 24px;background:#e7efeb;border-left:3px solid var(--teal)}code{font-size:13px}footer{font-size:12px;color:var(--muted);border-top:1px solid var(--line);padding-top:20px}
@media(max-width:800px){.stats{grid-template-columns:repeat(2,1fr)}.split{grid-template-columns:1fr}h1{font-size:32px}main{padding:24px}summary span{float:none;display:block}}
</style></head><body><header><div class="brand">Yubi Engineering Campus Challenge / Problem 01</div>
<h1>PrecisionBond</h1><p>Every cash flow accounted for. A deterministic bond pricing engine with explicit conventions, traceable calculations and measurable risk.</p>
<div class="brand">Offline demo &nbsp; / &nbsp; Synthetic market snapshot &nbsp; / &nbsp; 50-digit decimal arithmetic</div></header><main>
<nav><a href="#valuations">Valuations</a><a href="#sensitivity">Yield sensitivity</a><a href="#cashflows">Cash-flow audit</a><a href="#method">Method & scope</a></nav>
"""
    html += f"<div class='stats'><div class='stat'><strong>{len(results)}</strong><span>Sample term sheets</span></div>" \
            f"<div class='stat'><strong>50 digits</strong><span>Internal decimal precision</span></div>" \
            f"<div class='stat'><strong>{stats['throughput_per_second']:,.0f}/sec</strong><span>Warm dynamic full valuations, measured locally</span></div>" \
            f"<div class='stat'><strong>{stats['p95_us']:,.0f} us</strong><span>Warm dynamic p95, local benchmark</span></div></div>"
    html += f"<section id='valuations'><h2>Valuation ledger</h2><p class='muted'>Settlement {results[0].settlement} &middot; Prices per 100 original face &middot; DV01 in the instrument's currency</p>" \
            f"<div class='scroll'><table><thead><tr><th>Instrument</th><th>Clean</th><th>Accrued</th><th>Dirty</th><th>Modified duration</th><th>DV01 amount</th></tr></thead><tbody>{rows}</tbody></table></div></section>"
    html += f"<section id='sensitivity'><h2>The price-yield relationship</h2><p class='muted'>Parallel yield scenarios for {escape(results[0].bond_id)}. Every point is repriced by the engine.</p><div class='split'><div class='chart'>" \
            f"<svg viewBox='0 0 800 325' role='img' aria-label='Bond clean price decreases as yield increases'><line x1='70' y1='270' x2='740' y2='270' stroke='#d6e1df'/><line x1='70' y1='45' x2='70' y2='270' stroke='#d6e1df'/>" \
            f"<polyline fill='none' stroke='#087c6c' stroke-width='3' points='{points}'/><text x='8' y='65'>{display(high,2)}</text><text x='8' y='265'>{display(low,2)}</text>" \
            f"<text x='55' y='296'>-200 bp</text><text x='372' y='296'>Base yield</text><text x='694' y='296'>+200 bp</text></svg></div>" \
            f"<table><thead><tr><th>Yield shift (bp)</th><th>Clean / 100</th></tr></thead><tbody>{scenario_rows}</tbody></table></div></section>"
    html += "<section id='cashflows'><h2>Cash-flow audit trail</h2><p class='muted'>Expand an instrument to inspect accrual dates, adjusted payments and discounted amounts.</p>" + "".join(sections) + "</section>"
    html += f"<section id='method'><h2>Model boundaries are explicit</h2><div class='split'><div><p>Fixed, zero-coupon, step-coupon and amortizing bonds; five day counts; front stubs; supplied holiday calendars; periodic yield or dated zero-curve valuation.</p>" \
            f"<p>Cash flows on settlement are excluded. Currency amounts retain the original face basis. The complete JSON retains decimal strings; this report rounds values for display only.</p>" \
            f"<p class='muted'>Python {escape(benchmark['python'])} &middot; {escape(benchmark['platform'])} &middot; {benchmark['iterations_per_workload']} operations per benchmark workload. See benchmark.json for cold workloads, environment and measurement assumptions.</p></div>" \
            f"<div class='note'><strong>Demand elasticity is a separate estimate</strong><p>Log-log fit on the supplied synthetic observations: elasticity {display(demand.elasticity,4)}, R-squared {display(demand.r_squared,4)}.</p><p class='muted'>Descriptive fit only. It is not causal evidence or a live trading forecast. Callable bonds, floating rates, default risk and ex-coupon rules are outside this version.</p></div></div></section>" \
            "<footer>PrecisionBond / reproducible engineering prototype. No live market feed. No third-party Python dependencies. Generated from local sample inputs.</footer></main></body></html>"
    Path(path).write_text(html, encoding="utf-8")
