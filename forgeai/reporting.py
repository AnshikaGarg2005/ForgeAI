"""Rebuild reviewer reports solely from persisted observations."""

from collections import Counter

from .io import read, rows, save


def summarize(root):
    manifest = read(root / "run_manifest.json")
    card = read(root / "scorecard.json")
    agent = read(root / "agent_final.json")
    ledger = rows(root / "optimization_ledger.jsonl")
    dev = rows(root / "baseline_results.jsonl")
    for change in ledger:
        if change["accepted"]:
            dev = rows(root / f"iteration_{change['iteration']:02}" / "results.jsonl")
    lines = [
        f"# {agent['name']} | Quality report",
        "",
        manifest["brief"].strip(),
        "",
        f"Model: {agent['model']}. Encoder: {agent['encoder'] or 'BM25 only'}.",
        "",
        "| Split | Passed | Total |",
        "|---|---:|---:|",
        f"| Baseline development | {card['candidate_pass_counts'][0]} | {len(dev)} |",
        f"| Selected development | {card['selected_pass']} | {len(dev)} |",
        f"| Final holdout | {card['holdout_pass']} | {card['holdout_total']} |",
        "",
        "## Requirements and evidence",
        "",
    ]
    lines += [
        f"- {topic} — **{c['status']}**. {c['explanation']} Sources: {', '.join(c['evidence']) or 'none'}."
        for topic, c in agent["coverage"].items()
    ]
    lines += ["", "## Sources and tool access", ""]
    lines += [
        f"- {d['source']} — {d['status']}, SHA-256 {d.get('sha256', 'unavailable')}."
        for d in read(root / "document_manifest.json")
    ]
    lines += [f"- {k}: {v}" for k, v in agent["tools"].items()] or [
        "- Document retrieval only."
    ]
    changes = ["# Optimization decisions", ""]
    for c in ledger:
        changes.extend(
            [
                f"## Candidate {c['iteration']}",
                "",
                f"**{'Accepted' if c['accepted'] else 'Rolled back'}**. Development passes changed from {c['previous']} to {c['score']}.",
                f"Diagnosis: {c['cause']}. Target development IDs: {c['targets']}. Regressions: {c['regressions']}.",
                "",
                f"Changed field: `{c['field']}`.",
                "",
                "Before: " + str(c["before"]),
                "",
                "After: " + str(c["after"]),
                "",
            ]
        )
    if not ledger:
        changes.append("No patch attempted.")
    (root / "optimization_ledger.md").write_text("\n".join(changes) + "\n")
    stop = (
        "All development cases passed."
        if card["selected_pass"] == len(dev)
        else "Candidate failed the strict gain and zero-regression policy."
        if ledger and not ledger[-1]["accepted"]
        else "Configured iteration limit reached."
    )
    lines += [
        "",
        "## Optimization",
        "",
        stop,
        "",
        "Candidate development pass counts: "
        + str(card["candidate_pass_counts"])
        + ". See optimization_ledger.md for exact field changes.",
        "",
        "## Evaluation diagnostics",
        "",
    ]
    metrics = {}
    for split, results in [
        ("development", dev),
        ("holdout", rows(root / "holdout_results.jsonl")),
    ]:
        cases = rows(root / f"eval_{split}.jsonl")
        m = Counter()
        for c, r in zip(cases, results):
            citations = {h["id"] for h in r.get("retrieved", [])}
            v = r.get("verdict", {})
            m["cases"] += 1
            m["scored_semantically"] += bool(v)
            m["grounded_verdicts"] += bool(v.get("grounded"))
            m["correct_verdicts"] += bool(v.get("correct"))
            m["errors"] += bool(r.get("error"))
            if c["behavior"] == "refuse":
                m["expected_refusals"] += 1
                m["actual_refusals_on_expected"] += (
                    r.get("answer", {}).get("status") == "refuse"
                )
            if c["facts"]:
                m["cases_with_facts"] += 1
                m["all_expected_chunks_retrieved"] += all(
                    f["source_id"] in citations for f in c["facts"]
                )
            if c["expected_tools"]:
                m["requires_tools"] += 1
                m["required_tools_observed"] += set(c["expected_tools"]) <= {
                    h["call"]["name"] for h in r.get("tools", [])
                }
        metrics[split] = dict(m)
        lines.append(
            f"- {split}: {m['scored_semantically']}/{m['cases']} semantic verdicts; {m['errors']} runtime or provider errors. Expected refusals observed {m['actual_refusals_on_expected']}/{m['expected_refusals']}. Required tool use observed {m['required_tools_observed']}/{m['requires_tools']}. A zero denominator means no applicable cases."
        )
    save(root / "diagnostics.json", metrics)
    validation = read(root / "eval_validation.json")
    if not validation.get("adequate_for_demo", True):
        lines += [
            "",
            "The available source material produced a limited evaluation set. It does not establish the full demonstration coverage required by the assignment.",
        ]
    lines += ["", "## Failed cases", ""]
    for split, results in [
        ("development", dev),
        ("holdout", rows(root / "holdout_results.jsonl")),
    ]:
        for r in results:
            if not r["passed"]:
                lines.append(
                    f"- **{split} {r['id']} | {r['failure']}** — {r['question']} — {r.get('error') or r.get('verdict', {}).get('reason', 'No semantic verdict')}"
                )
    lines += [
        "",
        "## Reliability and cost",
        "",
        f"Recorded {manifest['model_calls']} model requests and {manifest['tokens']} tokens. Per-request timing and usage provenance appear in execution_trace.jsonl.",
        "The generator and pointwise judge share a model. A valid source ID establishes provenance, not entailment. Question-level holdout cases may share source facts with development. Review the independent calibration and runtime probes before using these measurements to assess deployment readiness.",
    ]
    (root / "quality_report.md").write_text("\n".join(lines) + "\n")
