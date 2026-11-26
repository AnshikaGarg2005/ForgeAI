"""Exercise a moved three-file package with its real configured model."""

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from forgeai.io import save
from forgeai.provider import Provider
from forgeai.runtime import load, respond


def probe(root, questions, out):
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder)
        for name in ("agent_final.json", "document_manifest.json", "chunks.json"):
            shutil.copy2(root / name, copy / name)
        agent, index = load(copy / "agent_final.json")
        provider = Provider(agent.model)
        results = []
        for question in questions:
            try:
                result = respond(agent, index, provider, question)
            except Exception as exc:
                result = {"error": str(exc)}
            results.append({"question": question, **result})
            save(out, {"package": root.name, "model": agent.model, "results": results})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("question", nargs="+")
    args = p.parse_args()
    probe(args.run, args.question, args.out)
