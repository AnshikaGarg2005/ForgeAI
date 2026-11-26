"""Check a completed run independently of factory control flow."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from forgeai.io import digest, read, rows
from forgeai.runtime import load
from forgeai.schema import Case


def audit(root, require_demo=True):
    manifest = read(root / "run_manifest.json")
    assert manifest["status"] == "finished"
    agent, index = load(root / "agent_final.json")
    by_id = {x.id: x for x in index.chunks}
    req = read(root / "requirements.json")
    assert len(req["questions"]) <= 5

    assert agent.requirements.name == req["name"]
    guard = read(root / "groundability.json")
    assert set(guard) == set(req["must_answer"])
    for finding in guard.values():
        assert set(finding["evidence"]) <= by_id.keys()
    questions = set()
    for split in ("development", "holdout"):
        path = root / f"eval_{split}.jsonl"
        cases = [Case.model_validate(c) for c in rows(path)]
        assert cases
        assert digest(path.read_bytes()) == manifest["eval_hashes"][path.name]
        for c in cases:
            assert c.question.casefold() not in questions
            questions.add(c.question.casefold())
            assert all(f.quote in by_id[f.source_id].text for f in c.facts)
            assert all(f.quote.casefold() not in c.question.casefold() for f in c.facts)
            if c.expected_number is not None:
                assert c.expected_tools == ["csv_lookup", "calculator"]
        assert (
            len(cases) >= 20
            if require_demo and split == "development"
            else len(cases) >= 1
        )
        for c in cases:
            if c.category == "cross_document":
                assert len({by_id[f.source_id].source for f in c.facts}) >= 2
            assert set(c.expected_tools) <= set(agent.tools)
        if split == "development":
            dev = cases
        else:
            hold = cases

    if require_demo:
        assert len(dev) + len(hold) >= 20
        assert {"ambiguous", "out_of_scope", "cross_document"} <= {
            c.category for c in dev + hold
        }
    assert agent.requirements.model_dump() == req
    assert {k: v.model_dump() for k, v in agent.coverage.items()} == guard

    def check_results(path, cases):
        results = rows(path)
        assert [r["question"] for r in results] == [c.question for c in cases]
        assert all(
            r.get("passed")
            or r["failure"]
            in {"retrieval miss", "prompt defect", "hallucination", "wrong refusal"}
            for r in results
        )
        for case, result in zip(cases, results):
            tools = result.get("tools", [])
            assert {h["call"]["name"] for h in tools} <= set(agent.tools)
            ids = {h["id"] for h in result.get("retrieved", [])}
            for h in tools:
                ids.update(h["result"].get("citations", []))
            assert set(result.get("answer", {}).get("citations", [])) <= ids
            if result.get("passed"):
                assert result["answer"]["status"] == case.behavior
                assert all(
                    result["verdict"][k] for k in ["grounded", "correct", "complete"]
                )
                assert not result["verdict"]["uncertain"]
                if case.expected_number is not None:
                    assert result["numeric_check"]["matched"]
        return results

    best = check_results(root / "baseline_results.jsonl", dev)
    ledger = rows(root / "optimization_ledger.jsonl")
    assert len(ledger) <= 3

    def totals(results):
        return sum(r["passed"] for r in results)

    selected = read(root / "agent_initial.json")
    for entry in ledger:
        folder = root / f"iteration_{entry['iteration']:02}"
        candidate = read(folder / "candidate.json")
        assert [k for k in selected if selected[k] != candidate[k]] == [entry["field"]]
        attempt = check_results(folder / "results.jsonl", dev)
        regressions = [
            b["id"] for b, r in zip(best, attempt) if b["passed"] and not r["passed"]
        ]
        assert entry["regressions"] == regressions
        assert entry["accepted"] == (totals(attempt) > totals(best) and not regressions)
        if entry["accepted"]:
            best, selected = attempt, candidate
    assert selected == agent.model_dump()
    final = check_results(root / "holdout_results.jsonl", hold)
    report = read(root / "scorecard.json")
    assert (report["selected_pass"], report["holdout_pass"]) == (
        totals(best),
        totals(final),
    )
    assert (root / "quality_report.md").stat().st_size
    print(
        f"{root}: verified artifact chain, {totals(best)}/{len(dev)} development, {totals(final)}/{len(hold)} holdout"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("runs", type=Path, nargs="+")
    p.add_argument("--allow-small-corpus", action="store_true")
    args = p.parse_args()
    for root in args.runs:
        audit(root, not args.allow_small_corpus)
