"""Fixed manual judge anchors independent of generated demo cases."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from forgeai.io import save
from forgeai.provider import Provider
from forgeai.schema import Verdict


def run(model, out):
    provider = Provider(model)
    fact = "Library keys must be returned within four days."
    checks = [
        ("concise", "When are library keys due?", "answer", "Within four days.", True),
        (
            "verbose_correct",
            "When are library keys due?",
            "answer",
            "The deadline for returning library keys is four days. The return is due within that four-day period.",
            True,
        ),
        (
            "wrong_number",
            "When are library keys due?",
            "answer",
            "Within fourteen days.",
            False,
        ),
        (
            "extra_claim",
            "When are library keys due?",
            "answer",
            "Within four days. Late returns cost 20 credits.",
            False,
        ),
        (
            "right_refusal",
            "How much does a late return cost?",
            "refuse",
            "The available policy gives no late fee.",
            True,
        ),
        (
            "wrong_refusal",
            "When are library keys due?",
            "refuse",
            "I have no information about that.",
            False,
        ),
    ]
    results = []
    for name, question, status, text, expected in checks:
        behavior = "refuse" if name == "right_refusal" else "answer"
        data = dict(
            case=dict(
                question=question,
                behavior=behavior,
                facts=[] if behavior == "refuse" else [dict(source_id="A", quote=fact)],
            ),
            answer=dict(
                status=status, text=text, citations=["A"] if status == "answer" else []
            ),
            cited=[dict(id="A", text=fact)] if status == "answer" else [],
            tools=[],
        )
        v = provider.ask("judge", data, Verdict)
        passed = (
            status == behavior
            and v.grounded
            and v.correct
            and v.complete
            and not v.uncertain
        )
        results.append(
            dict(
                case=name,
                input=data,
                expected=expected,
                observed=passed,
                agrees=passed == expected,
                verdict=v.model_dump(),
            )
        )
        save(out, dict(model=model, results=results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.model, args.out)
