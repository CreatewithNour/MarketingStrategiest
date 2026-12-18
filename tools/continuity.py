"""Private project history and interpretation of supplied creative results."""

from intake import SCHEMAS
from metrics import creative_signals
from workflow import digest, require, validate


def memory(r, p, previous):
    brand = p.get("brand_id", p["project_id"])
    version = 1
    parent = None
    changed = []
    if previous is not None:
        require(
            previous["version"] == "video.v2"
            and previous["project_id"] == p["project_id"]
            and previous["product_id"] == r["product_id"]
            and previous["mode"] == r["mode"]
            and previous["package_id"] == r["package_id"],
            "different project or product",
        )
        old = previous["research"]
        require(
            all(old[k] == r[k] for k in ("market", "language", "product_url")),
            "different market or product URL",
        )
        require(
            r["revision"] > old["revision"] or r == old,
            "research revision must advance for changes",
        )
        history = previous["knowledge"]
        require(history["brand_id"] == brand, "different brand")
        parent = digest(previous)
        version = history["version"] + 1
        changed = [k for k, v in p["strategy"].items() if v != history["strategy"][k]]
    return {
        "version": version,
        "brand_id": brand,
        "parent": parent,
        "changed": changed,
        "strategy": p["strategy"],
    }


def feedback(previous, packet):
    require(
        previous and previous["status"] == "approved" and previous["mode"] == "live",
        "supply approved prior campaign",
    )
    validate(SCHEMAS / "creative-feedback.v2.json", packet)
    require(
        all(
            packet[k] == previous[k]
            for k in ("project_id", "product_id", "fingerprint")
        ),
        "feedback identity mismatch",
    )
    matrix = previous["views"]["creative-testing-matrix"]
    tests = {
        row["id"]: row
        for row in matrix["tests"]
        if row["priority_group"] == "first wave"
    }
    seen = set()
    results = {}
    for entry in packet["results"]:
        creative = entry["creative_id"]
        row = entry["measurement"]
        require(
            creative in tests and row["currency"] == matrix["currency"],
            "unknown creative or currency",
        )
        key = (creative, row["test"], row["variant"], row["window"])
        require(key not in seen and entry["id"] not in results, "duplicate measurement")
        seen.add(key)
        values = creative_signals(row)
        results[entry["id"]] = {
            "creative_id": creative,
            "hypothesis": tests[creative]["hypothesis"],
            "measurement": row,
            "signals": values,
        }
    return results
