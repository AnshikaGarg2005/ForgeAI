import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from .endpoint import default_model
from .factory import build, score
from .io import rows
from .provider import BudgetExceeded, Provider
from .runtime import load, respond
from .schema import Case


def main():
    parser = argparse.ArgumentParser(prog="forgeai")
    sub = parser.add_subparsers(dest="cmd", required=True)
    doctor = sub.add_parser("doctor")
    doctor.add_argument("--model", default=default_model())
    doctor.add_argument("--encoder")
    doctor.add_argument("--out", type=Path, default=Path("runs"))
    for name in ["build", "demo"]:
        p = sub.add_parser(name)
        if name == "demo":
            p.add_argument(
                "--name", choices=["crew_welfare", "spare_parts"], required=True
            )
        else:
            p.add_argument("--brief-file", type=Path, required=True)
            p.add_argument("--docs", type=Path, required=True)
        p.add_argument("--out", type=Path)
        p.add_argument("--model", default=default_model())
        p.add_argument("--encoder")
        p.add_argument(
            "--max-calls",
            type=int,
            default=120,
            help="Total hosted attempts allowed for this run, including retries.",
        )
        p.add_argument("--max-tokens", type=int, default=2000000)
        p.add_argument("--max-seconds", type=float, default=14400)
        p.add_argument("--iterations", type=int, choices=range(4), default=3)
        if name == "build":
            p.add_argument(
                "--resume",
                action="store_true",
                help="Resume a saved incomplete run from its validated checkpoints.",
            )
        mode = p.add_mutually_exclusive_group()
        mode.add_argument("--interactive", action="store_true")
        mode.add_argument("--unattended", action="store_true")
    for name in ["chat", "evaluate"]:
        p = sub.add_parser(name)
        p.add_argument("--agent", type=Path, required=True)
        p.add_argument(
            "--max-calls",
            type=int,
            default=120,
            help="Total model attempts allowed for this chat session or evaluation.",
        )
        p.add_argument("--max-tokens", type=int, default=200000)
        p.add_argument("--max-seconds", type=float, default=3600)
    comparison = sub.add_parser("compare")
    comparison.add_argument("--reference", type=Path, required=True)
    comparison.add_argument("--candidate", type=Path, required=True)
    comparison.add_argument("--out", type=Path, required=True)
    for experiment in ("tournament", "regression"):
        xp = sub.add_parser(experiment)
        xp.add_argument("--agent", type=Path, required=True)
        xp.add_argument("--out", type=Path, required=True)
        if experiment == "regression":
            xp.add_argument("--docs", type=Path, required=True)
    a = parser.parse_args()
    if a.cmd in ("tournament", "regression"):
        from .experiments import regression, tournament

        result = (
            tournament(a.agent, a.out)
            if a.cmd == "tournament"
            else regression(a.agent, a.docs, a.out)
        )
        print(json.dumps(result, indent=2))
        return
    if a.cmd == "compare":
        from .comparison import compare

        print(json.dumps(compare(a.reference, a.candidate, a.out), indent=2))
        return
    if a.cmd == "doctor":
        from .doctor import inspect

        report = inspect(a.model, a.out, a.encoder)
        print(json.dumps(report, indent=2))
        raise SystemExit(bool(report["errors"]))
    if a.cmd in ("build", "demo"):
        if a.cmd == "demo":
            folder = Path("demos") / a.name
            brief = folder / "brief.txt"
            docs = folder / "documents"
        else:
            brief, docs = a.brief_file, a.docs
        out = a.out or Path("runs") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        print("Run directory:", out, flush=True)
        try:
            build(
                brief.read_text(),
                docs,
                out,
                a.model,
                a.encoder,
                a.interactive,
                a.iterations,
                dict(calls=a.max_calls, tokens=a.max_tokens, seconds=a.max_seconds),
                resume=getattr(a, "resume", False),
            )
        except BudgetExceeded as exc:
            print(
                f"Build paused: {exc}\nPartial progress is saved in {out}. "
                "After provider limits reset, resume the same run with --resume.",
                file=sys.stderr,
            )
            raise SystemExit(2) from None
        except ValueError as exc:
            print(f"Build could not continue: {exc}", file=sys.stderr)
            raise SystemExit(2) from None
    else:
        agent, index = load(a.agent)
        provider = Provider(
            agent.model,
            calls=a.max_calls,
            tokens=a.max_tokens,
            seconds=a.max_seconds,
        )
        if a.cmd == "evaluate":
            cases = [
                Case.model_validate(x)
                for x in rows(a.agent.parent / "eval_development.jsonl")
            ]
            dest = a.agent.parent / f"replay-{datetime.now():%Y%m%d-%H%M%S-%f}.jsonl"
            results = score(agent, index, provider, cases, dest)
            print(sum(r["passed"] for r in results), "/", len(results), dest)
        else:
            while True:
                try:
                    q = input("Question (/quit to exit)> ")
                except EOFError:
                    break
                if q == "/quit":
                    break
                try:
                    print(json.dumps(respond(agent, index, provider, q), indent=2))
                except Exception as e:
                    print("Request failed:", str(e))


if __name__ == "__main__":
    main()
