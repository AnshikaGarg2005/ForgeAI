"""Render a measured comparison from the benchmark and each original trace."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from forgeai.io import read, rows


def render(root):
    comparison = read(root / "comparison.json")
    lines = [
        "# Hosted and local ForgeAI runs",
        "",
        "The hosted agent and semantic judge used Groq gpt-oss-20b. The historical local agent and judge used Qwen2.5-1.5B-Instruct. Both used the same synthetic source corpora and cached MiniLM encoder.",
        "",
        "| Domain | Provider | Development | Holdout | Model-stage trace entries | Sum of request seconds | Whole-run seconds |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    notes = []
    for domain, pair in comparison.items():
        local = Path("artifacts") / ("final_" + domain)
        host = root / domain
        for label, path in [("local", local), ("groq", host)]:
            obs = pair[label]
            elapsed = (
                f"{pair['hosted_elapsed_seconds']:.1f}"
                if label == "groq"
                else "unrecorded"
            )
            lines.append(
                f"| {domain} | {label} | {obs['selected_pass']}/{obs['development_total']} | {obs['holdout_pass']}/{obs['holdout_total']} | {len(rows(path / 'execution_trace.jsonl'))} | {obs['request_seconds']:.1f} | {elapsed} |"
            )
        for split in ("development", "holdout"):
            file = f"eval_{split}.jsonl"
            a, b = rows(local / file), rows(host / file)
            identical = sum(case in b for case in a)
            notes.append(
                f"- {domain}, {split}: {identical}/{len(a)} local case records also appear verbatim among the {len(b)} hosted cases."
            )
        notes.append(
            f"- {domain}: cumulative model request time decreased by {100 * (1 - pair['groq']['request_seconds'] / pair['local']['request_seconds']):.1f}%."
        )
    lines += [
        "",
        "## Comparability",
        "",
        *notes,
        "",
        "The request timers include free-tier throttling and retries. End-to-end local runtime was not recorded. Different numbers of optimizer iterations affect total runtime. Score differences include changes in both the answering model and the judge. Each holdout contains only five cases.",
    ]
    (root / "comparison.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    render(parser.parse_args().root)
