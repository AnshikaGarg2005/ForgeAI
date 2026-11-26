"""Replay immutable cases against a second package, tracking obsolete references."""

from .factory import score
from .io import read, rows, save
from .provider import Provider
from .runtime import load
from .schema import Case


def compare(reference, candidate, out):
    old, _ = load(reference)
    new, index = load(candidate)
    out.mkdir(parents=True, exist_ok=False)
    before = {
        r["source"]: r.get("sha256") for r in read(reference.parent / old.manifest)
    }
    after = {
        r["source"]: r.get("sha256") for r in read(candidate.parent / new.manifest)
    }
    cases = [
        Case.model_validate(c)
        for c in rows(reference.parent / "eval_development.jsonl")
    ]
    old_results = rows(reference.parent / "baseline_results.jsonl")
    for e in rows(reference.parent / "optimization_ledger.jsonl"):
        if e["accepted"]:
            old_results = rows(
                reference.parent / f"iteration_{e['iteration']:02}" / "results.jsonl"
            )
    previous = {r["question"]: r["passed"] for r in old_results}
    usable = []
    obsolete = []
    for case in cases:
        mapped = case.model_copy(deep=True)
        for fact in mapped.facts:
            matches = [c for c in index.chunks if fact.quote in c.text]
            exact = next((c for c in matches if c.id == fact.source_id), None)
            if not exact and len(matches) != 1:
                break
            fact.source_id = (exact or matches[0]).id
        else:
            usable.append(mapped)
            continue
        obsolete.append(case.question)
    results = score(
        new,
        index,
        Provider(new.model, out / "execution_trace.jsonl"),
        usable,
        out / "results.jsonl",
    )
    report = {
        "reference_model": old.model,
        "candidate_model": new.model,
        "changed_files": [
            k
            for k in sorted(before.keys() | after.keys())
            if before.get(k) != after.get(k)
        ],
        "unresolved_or_obsolete": obsolete,
        "comparable": len(results),
        "passed": sum(r["passed"] for r in results),
        "new_failures": [
            r["question"]
            for r in results
            if previous.get(r["question"]) and not r["passed"]
        ],
        "fixed": [
            r["question"]
            for r in results
            if not previous.get(r["question"]) and r["passed"]
        ],
    }
    save(out / "comparison.json", report)
    return report
