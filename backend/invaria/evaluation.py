"""Versioned case labels; metrics apply only to this corpus and split."""

import hashlib
import json
from collections import Counter
from pathlib import Path

from .engine import analyze
from .ingestion import FIXTURES, inventory


def evaluate(split="all"):
    raw = (Path(__file__).parent / "evaluation.json").read_bytes()
    manifest = json.loads(raw)
    cases, totals = [], Counter()
    for case in manifest["cases"]:
        if split != "all" and case["split"] != split:
            continue
        files = inventory(FIXTURES / case["fixture"])[0] if "fixture" in case else case["files"]
        report = analyze(files)
        expected = Counter(case["expected_rules"])
        actual = Counter(f.rule_id for f in report["findings"])
        supported = bool(report["coverage"]["resolved_routes"]) if case.get("requires_routes") else True
        totals.update(tp=sum((actual & expected).values()), fp=sum((actual - expected).values()),
                      fn=sum((expected - actual).values()), unsupported=not supported)
        cases.append({"id": case["id"], "split": case["split"], "expected": dict(expected),
                      "actual": dict(actual), "supported": supported,
                      "passed": actual == expected and supported == case.get("supported", True),
                      "rationale": case["rationale"]})
    return {"manifest_version": manifest["version"], "manifest_sha256": hashlib.sha256(raw).hexdigest(),
            "split": split, "cases": cases, "counts": dict(totals),
            "precision": totals["tp"] / (totals["tp"] + totals["fp"]) if totals["tp"] + totals["fp"] else None,
            "recall": totals["tp"] / (totals["tp"] + totals["fn"]) if totals["tp"] + totals["fn"] else None,
            "passed": all(c["passed"] for c in cases),
            "caveat": "Small hand-authored corpus, not independently labeled. Held-out cases are frozen for future changes; these results do not establish general accuracy."}
