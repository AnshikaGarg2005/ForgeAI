"""Read-only inspection of a running build; all counts come from artifacts."""

import argparse
import json
from pathlib import Path


def inspect(run):
    trace = run / "execution_trace.jsonl"
    events = (
        [json.loads(line) for line in trace.read_text().splitlines() if line]
        if trace.exists()
        else []
    )
    result = {"run": run.name, "completed_model_calls": len(events)}
    if events:
        result["last_stage"] = events[-1]["stage"]
    for name in ("eval_generation_progress", "run_manifest", "scorecard"):
        path = run / (name + ".json")
        if path.exists():
            data = json.loads(path.read_text())
            if name == "eval_generation_progress":
                result.update(
                    generator_round=data["round"],
                    accepted=len(data["accepted"]),
                    rejected=len(data["rejected"]),
                )
            elif name == "run_manifest":
                result.update(status=data["status"], error=data.get("error"))
            else:
                result.update(
                    development=data["selected_pass"], holdout=data["holdout_pass"]
                )
    for f in sorted(run.rglob("*results.jsonl")):
        result[str(f.relative_to(run))] = len(f.read_text().splitlines())
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("runs", type=Path, nargs="+")
    for run in parser.parse_args().runs:
        print(json.dumps(inspect(run)))
