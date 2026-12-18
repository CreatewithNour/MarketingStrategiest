"""Compute descriptive metrics for one arm. Never infers a winner."""

import json
import sys
from pathlib import Path

from workflow import ROOT, read, require, validate


def ratio(a, b):
    return a / b if b else None


def creative_signals(row):
    require(row["retained"] <= row["hooks"] <= row["starts"], "use nested video counts")
    return {
        "hook_rate": ratio(row["hooks"], row["starts"]),
        "hold_rate": ratio(row["retained"], row["hooks"]),
        "retention": ratio(row["retained"], row["starts"]),
        "ctr": ratio(row["clicks"], row["impressions"]),
        "conversion": ratio(row["orders"], row["sessions"]),
    }


def metrics(row):
    validate(ROOT / "shared-schemas/performance.json", row)
    revenue = row["net_revenue"]
    spend = row["spend"]
    contribution = revenue - row["variable_cost"] - spend
    return {
        "test": row["test"],
        "variant": row["variant"],
        **creative_signals(row),
        "cpc": ratio(spend, row["clicks"]),
        "cpa": ratio(spend, row["orders"]),
        "roas": ratio(revenue, spend),
        "aov": ratio(revenue, row["orders"]),
        "contribution": contribution,
        "margin": ratio(contribution, revenue) if revenue > 0 else None,
    }


if __name__ == "__main__":
    print(json.dumps(metrics(read(Path(sys.argv[1]))), indent=2))
