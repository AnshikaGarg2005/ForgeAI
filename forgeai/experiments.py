"""Optional experiments over completed packages. Holdout files are never opened."""

from .factory import build, score
from .io import read, rows, save
from .provider import Provider
from .runtime import load
from .schema import Case, PromptDraft


def tournament(reference, out):
    out.mkdir(parents=True, exist_ok=False)
    agent, index = load(reference)
    p = Provider(agent.model, out / "execution_trace.jsonl")
    alt = p.ask(
        "alternative",
        {"objective": agent.requirements.objective, "incumbent": agent.system_prompt},
        PromptDraft,
    )
    cases = [
        Case.model_validate(c)
        for c in rows(reference.parent / "eval_development.jsonl")
    ]
    results = []
    for i, prompt in enumerate([agent.system_prompt, alt.system_prompt], 1):
        candidate = agent.model_copy(update={"system_prompt": prompt})
        save(out / f"prompt_{i}.json", {"system_prompt": prompt})
        results.append(
            score(candidate, index, p, cases, out / f"prompt_{i}_results.jsonl")
        )
    counts = [sum(r["passed"] for r in rr) for rr in results]
    regress = [r["id"] for r, s in zip(*results) if r["passed"] and not s["passed"]]
    winner = 2 if counts[1] > counts[0] and not regress else 1
    report = dict(
        counts=counts,
        total=len(cases),
        winner=winner,
        regressions=regress,
        split="development",
    )
    save(out / "tournament.json", report)
    return report


def regression(reference, docs, out):
    from .comparison import compare

    agent, _ = load(reference)
    out.mkdir(parents=True, exist_ok=False)
    build(
        read(reference.parent / "run_manifest.json")["brief"],
        docs,
        out / "rebuilt",
        agent.model,
        agent.encoder,
    )
    return compare(reference, out / "rebuilt" / "agent_final.json", out / "replay")
