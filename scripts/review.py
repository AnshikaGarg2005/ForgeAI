"""Summarize observed runs after the independent audit succeeds."""

import argparse
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from audit_run import audit

from forgeai.io import read, rows, save


def review(root):
    audit(root)
    card = read(root / "scorecard.json")
    ledger = rows(root / "optimization_ledger.jsonl")
    results = rows(root / "baseline_results.jsonl")
    for e in ledger:
        if e["accepted"]:
            results = rows(root / f"iteration_{e['iteration']:02}" / "results.jsonl")
    hold = rows(root / "holdout_results.jsonl")

    def stats(items):
        cats = collections.defaultdict(list)
        for i in items:
            cats[i["category"]].append(i)
        return {
            k: {"passed": sum(r["passed"] for r in rs), "total": len(rs)}
            for k, rs in cats.items()
        }

    trace = rows(root / "execution_trace.jsonl")
    agent = read(root / "agent_final.json")
    return dict(
        model=agent["model"],
        tools=agent["tools"],
        restrictions={k: v["status"] for k, v in agent["coverage"].items()},
        baseline=card["candidate_pass_counts"][0],
        development=card["selected_pass"],
        development_total=len(results),
        holdout=card["holdout_pass"],
        holdout_total=len(hold),
        development_by_category=stats(results),
        holdout_by_category=stats(hold),
        errors=dict(
            collections.Counter(i["failure"] for i in results + hold if not i["passed"])
        ),
        model_calls=len(trace),
        tokens=sum(t.get("tokens", 0) for t in trace),
        request_seconds=round(sum(t["seconds"] for t in trace), 2),
        attempts=ledger,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("runs", type=Path, nargs="+")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    save(args.out, {r.name: review(r) for r in args.runs})
