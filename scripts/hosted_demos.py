"""Run and resume the two Groq demonstrations, then write a measured comparison."""

import argparse
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from audit_run import audit

from forgeai.endpoint import GROQ, MODEL, endpoint, headers
from forgeai.factory import build
from forgeai.io import digest, read, rows, save


def finish(run):
    if not (run / "scorecard.json").exists():
        return False
    audit(run)
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path)
    args = parser.parse_args()
    if endpoint() != GROQ:
        raise SystemExit("Hosted benchmark requires the Groq endpoint.")
    headers(GROQ)
    root = args.run_root or Path("runs") / datetime.now(timezone.utc).strftime(
        "groq-%Y%m%dT%H%M%SZ"
    )
    root.mkdir(parents=True, exist_ok=True)
    comparison = (
        read(root / "comparison.json") if (root / "comparison.json").exists() else {}
    )
    for name in ["crew_welfare", "spare_parts"]:
        src = Path("demos") / name
        old = Path("artifacts") / ("final_" + name)
        out = root / name
        started = time.monotonic()
        if not finish(out):
            if (out / "run_manifest.json").exists():
                status = read(out / "run_manifest.json")
                if status["status"] == "finished":
                    if not finish(out):
                        raise SystemExit(f"Artifact audit failed: {out}")
                else:
                    out = out.with_name(
                        name + "_retry_" + datetime.now(timezone.utc).strftime("%H%M%S")
                    )
                    build(
                        (src / "brief.txt").read_text(),
                        src / "documents",
                        out,
                        MODEL,
                        "sentence-transformers/all-MiniLM-L6-v2",
                        limits={"seconds": 21600},
                    )
            else:
                build(
                    (src / "brief.txt").read_text(),
                    src / "documents",
                    out,
                    MODEL,
                    "sentence-transformers/all-MiniLM-L6-v2",
                    limits={"seconds": 21600},
                )
            audit(out)
        elapsed = time.monotonic() - started
        pair = {}
        for label, folder in [("local", old), ("groq", out)]:
            c = read(folder / "scorecard.json")
            pair[label] = {
                k: c[k]
                for k in (
                    "candidate_pass_counts",
                    "development_total",
                    "selected_pass",
                    "holdout_pass",
                    "holdout_total",
                )
            }
            pair[label]["request_seconds"] = round(
                sum(t["seconds"] for t in rows(folder / "execution_trace.jsonl")), 2
            )
        pair["hosted_elapsed_seconds"] = round(elapsed, 2)
        pair["same_cases"] = {
            s: digest((old / f"eval_{s}.jsonl").read_bytes())
            == digest((out / f"eval_{s}.jsonl").read_bytes())
            for s in ["development", "holdout"]
        }
        comparison[name] = pair
        save(root / "comparison.json", comparison)
        print(root / "comparison.json", flush=True)


if __name__ == "__main__":
    main()
