"""Pure-Python financial math: NPV, IRR, payback, profitability index."""


def npv(rate, flows):
    return sum(cf / (1 + rate) ** t for t, cf in enumerate(flows))


def irr(flows, lo=-0.99, hi=10.0):
    """IRR by bisection. Returns None when no sign change exists."""
    f_lo, f_hi = npv(lo, flows), npv(hi, flows)
    if f_lo * f_hi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        f_mid = npv(mid, flows)
        if f_lo * f_mid <= 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2


def payback(flows):
    """Years until cumulative cash flow turns positive (interpolated)."""
    cum = 0.0
    for t, cf in enumerate(flows):
        prev, cum = cum, cum + cf
        if t > 0 and cum >= 0 > prev:
            return t - 1 + (-prev) / cf
    return None


def build_flows(investment, cash_flows, salvage=0.0, multiplier=1.0):
    flows = [-investment] + [c * multiplier for c in cash_flows]
    if len(flows) > 1:
        flows[-1] += salvage
    return flows


def analyze(flows, rate):
    disc = [cf / (1 + rate) ** t for t, cf in enumerate(flows)]
    inv = -flows[0]
    inflow, pv_in = sum(flows[1:]), sum(disc[1:])
    value = sum(disc)
    return {
        "npv": value,
        "irr": irr(flows),
        "payback": payback(flows),
        "disc_payback": payback(disc),
        "pi": pv_in / inv if inv else 0.0,
        "roi": (inflow - inv) / inv if inv else 0.0,
        "inflow": inflow,
        "pv_inflow": pv_in,
        "net": inflow - inv,
        "avg": inflow / (len(flows) - 1) if len(flows) > 1 else 0.0,
        "mos": value / pv_in if pv_in else 0.0,
        "disc": disc,
    }
