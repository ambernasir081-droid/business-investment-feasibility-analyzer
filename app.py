"""Business Investment Feasibility Analyzer - Giving Tree Lending (pure Python / Streamlit)."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from finance import analyze, build_flows, npv

st.set_page_config(page_title="Feasibility Analyzer | Giving Tree Lending",
                   page_icon="🌳", layout="wide", initial_sidebar_state="expanded")

GREEN, AMBER, BLUE, RED = "#1f7a4d", "#d98a1c", "#2f6fb5", "#c0392b"

# ---------------- Side dashboard: inputs ----------------
with st.sidebar:
    st.markdown("## 🌳 Giving Tree Lending")
    st.caption("Home Loan Specialists")
    st.markdown("### Project inputs")
    cur = st.text_input("Currency symbol", "Rs ")
    inv = st.number_input("Initial investment", min_value=0.0, value=1_000_000.0, step=50_000.0)
    rate_pct = st.number_input("Discount rate (%)", value=12.0, step=0.5)
    years = st.slider("Project life (years)", 1, 15, 5)
    base = st.number_input("Year-1 net cash flow", value=300_000.0, step=10_000.0)
    growth = st.number_input("Yearly cash flow growth (%)", value=5.0, step=0.5)
    salvage = st.number_input("Salvage value (last year)", min_value=0.0, value=100_000.0, step=10_000.0)

rate = rate_pct / 100


def money(x):
    return f"{'-' if x < 0 else ''}{cur}{abs(x):,.0f}"


def pct(x):
    return "n/a" if x is None else f"{x * 100:.2f}%"


def yrs(x):
    return "Never" if x is None else f"{x:.2f} yrs"


# ---------------- Page skeleton ----------------
st.title("Business Investment Feasibility Analyzer")
st.caption("Discounted cash flow · NPV · IRR · Payback — updates instantly as you change the inputs.")
top = st.container()
t_dash, t_sens, t_scen, t_dcf = st.tabs(["📊 Dashboard", "🎚 Sensitivity", "⚖ Scenarios", "🧾 Cash flows & DCF table"])

# ---------------- Editable cash flows ----------------
with t_dcf:
    st.markdown("**Yearly net cash flows** (double-click a cell to edit)")
    default = [round(base * (1 + growth / 100) ** i) for i in range(years)]
    df_in = pd.DataFrame({"Year": range(1, years + 1), "Cash flow": default})
    edited = st.data_editor(df_in, hide_index=True, disabled=["Year"],
                            key=f"cf-{years}-{base}-{growth}")
cfs = [float(v) for v in edited["Cash flow"].fillna(0)]

flows = build_flows(inv, cfs, salvage)
m = analyze(flows, rate)
good = m["npv"] > 0

# ---------------- Verdict + KPIs ----------------
with top:
    if good:
        st.success(f"**ACCEPT: positive NPV.** At {rate_pct:g}% the project adds {money(m['npv'])} of value in today's money.")
    else:
        st.error(f"**REJECT: negative NPV.** At {rate_pct:g}% the project destroys {money(-m['npv'])} of value in today's money.")
    c = st.columns(6)
    c[0].metric("Net Present Value", money(m["npv"]))
    c[1].metric("IRR", pct(m["irr"]), None if m["irr"] is None else f"{(m['irr'] - rate) * 100:+.2f} pts vs hurdle")
    c[2].metric("Payback", yrs(m["payback"]))
    c[3].metric("Discounted payback", yrs(m["disc_payback"]))
    c[4].metric("Profitability index", f"{m['pi']:.2f}")
    c[5].metric("ROI", pct(m["roi"]))

with t_dcf:
    dcf = pd.DataFrame({
        "Year": range(len(flows)),
        "Cash flow": [money(x) for x in flows],
        "Discount factor": [f"{1 / (1 + rate) ** t:.4f}" for t in range(len(flows))],
        "Present value": [money(x) for x in m["disc"]],
        "Cumulative PV": [money(x) for x in pd.Series(m["disc"]).cumsum()],
    })
    st.dataframe(dcf, hide_index=True)

# ---------------- Charts ----------------
LAYOUT = dict(template="plotly_white", margin=dict(l=10, r=10, t=40, b=10), height=330)
cum_u = list(pd.Series(flows).cumsum())
cum_d = list(pd.Series(m["disc"]).cumsum())
xs = list(range(len(flows)))

with t_dash:
    a, b = st.columns(2)
    fig = go.Figure(go.Bar(x=xs, y=flows, text=[f"{v/1e3:,.0f}k" for v in flows], textposition="outside",
                           marker_color=[RED if v < 0 else GREEN for v in flows]))
    fig.update_layout(title="Annual cash flow", xaxis_title="Year", **LAYOUT)
    a.plotly_chart(fig)

    fig = go.Figure()
    fig.add_scatter(x=xs, y=cum_u, name="Undiscounted", line=dict(color=BLUE, width=3), mode="lines+markers")
    fig.add_scatter(x=xs, y=cum_d, name="Discounted", line=dict(color=GREEN, width=3), mode="lines+markers")
    fig.add_hline(y=0, line_color="grey")
    fig.update_layout(title="Cumulative cash flow", xaxis_title="Year", legend=dict(orientation="h", y=-0.25), **LAYOUT)
    b.plotly_chart(fig)

    a, b = st.columns(2)
    top_rate = max(0.3, rate * 1.6, (m["irr"] or 0) * 1.5 if (m["irr"] or 0) < 2 else 0.3)
    grid = [top_rate * i / 60 for i in range(61)]
    fig = go.Figure(go.Scatter(x=[g * 100 for g in grid], y=[npv(g, flows) for g in grid],
                               line=dict(color=AMBER, width=3), name="NPV"))
    fig.add_hline(y=0, line_color="grey")
    fig.add_vline(x=rate_pct, line_dash="dash", line_color=GREEN, annotation_text="Your rate")
    if m["irr"] is not None and 0 < m["irr"] <= top_rate:
        fig.add_vline(x=m["irr"] * 100, line_dash="dash", line_color=RED, annotation_text="IRR")
    fig.update_layout(title="NPV profile", xaxis_title="Discount rate (%)", showlegend=False, **LAYOUT)
    a.plotly_chart(fig)

    b.markdown("##### Financial summary")
    b.table(pd.DataFrame({"Metric": ["Initial investment", "Total cash inflows", "PV of inflows",
                                      "Net profit (undiscounted)", "Average annual cash flow",
                                      "Project life", "Discount rate", "Margin of safety"],
                          "Value": [money(inv), money(m["inflow"]), money(m["pv_inflow"]), money(m["net"]),
                                    money(m["avg"]), f"{years} years", f"{rate_pct:g}%", pct(m["mos"])]}
                         ).set_index("Metric"))

# ---------------- Sensitivity ----------------
with t_sens:
    rows = []
    for d in (-6, -4, -2, 0, 2, 4, 6):
        r = max(0.0, rate_pct + d)
        v = npv(r / 100, flows)
        rows.append({"Discount rate": f"{r:.1f}%", "NPV": money(v), "Decision": "Accept" if v > 0 else "Reject"})
    st.dataframe(pd.DataFrame(rows).drop_duplicates("Discount rate"), hide_index=True)

# ---------------- Scenarios ----------------
with t_scen:
    rows = []
    for name, mult in (("Pessimistic (-20%)", 0.8), ("Base case", 1.0), ("Optimistic (+20%)", 1.2)):
        s = analyze(build_flows(inv, cfs, salvage, mult), rate)
        rows.append({"Scenario": name, "NPV": money(s["npv"]), "IRR": pct(s["irr"]), "Payback": yrs(s["payback"])})
    st.dataframe(pd.DataFrame(rows), hide_index=True)

st.divider()
st.caption("© Giving Tree Lending · Estimates are for decision support only and are not financial advice.")
