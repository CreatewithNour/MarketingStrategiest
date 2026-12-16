"""Per-order offer scenarios, with explicit costs in the selling currency."""

from decimal import ROUND_HALF_UP, Decimal

from contracts import NUMBER, POS, TEXT, ident, obj

COSTS = (
    "unit_cost",
    "shipping",
    "tax",
    "fees",
    "expected_refunds",
    "return_handling",
    "other",
)
AMOUNTS = ("price", "reference_price", *COSTS, "cpa")
MONEY = {"anyOf": [NUMBER, {"type": "null"}]}
SCENARIO = obj(
    offer_id=ident("O"),
    label=TEXT,
    currency={"type": "string", "pattern": "^[A-Z]{3}$"},
    units=POS,
    **dict.fromkeys(AMOUNTS, MONEY),
)


def evaluate(data):
    """Price is total collected including shipping and tax. All costs except unit_cost are per order."""
    values = {k: Decimal(str(data[k])) for k in AMOUNTS if data[k] is not None}
    if not all(d.is_finite() and d >= 0 for d in values.values()):
        raise ValueError("use finite nonnegative amounts")
    result = {k: data[k] for k in ("offer_id", "label", "currency")}

    def rounded(x):
        return float(x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    price = values.get("price")
    ref = values.get("reference_price")
    if price is not None and ref and price <= ref:
        result["discount_percent"] = rounded(100 * (ref - price) / ref)
    missing = [k for k in ("price", *COSTS) if k not in values]
    result["missing"] = missing + (["cpa"] if "cpa" not in values else [])
    if missing:
        return dict(result, status="incomplete")
    net = price - values["tax"] - values["expected_refunds"]
    cost = values["unit_cost"] * data["units"] + sum(
        values[k] for k in ("shipping", "fees", "return_handling", "other")
    )
    pre = net - cost
    after = pre - values["cpa"] if "cpa" in values else None
    return dict(
        result,
        status="no positive acquisition budget"
        if pre <= 0
        else "CPA unknown"
        if after is None
        else "loss"
        if after < 0
        else "break even"
        if after == 0
        else "positive",
        net_revenue=rounded(net),
        before_ads=rounded(pre),
        break_even_cpa=rounded(pre) if pre >= 0 else None,
        break_even_roas=rounded(net / pre) if pre > 0 else None,
        after_ads=rounded(after) if after is not None else None,
        margin_percent=rounded(100 * after / net)
        if after is not None and net > 0
        else None,
    )
