import json
import sys
import tempfile
import urllib.request
from importlib.metadata import version
from pathlib import Path

from .endpoint import endpoint, headers, open_request


def inspect(model, out, encoder=None):
    url = endpoint()
    report = {
        "python": sys.version.split()[0],
        "dependencies": {k: version(k) for k in ("pydantic", "pypdf", "numpy")},
        "provider": url,
        "model": model,
        "encoder": encoder or "lexical only",
    }
    errors = []
    if not (3, 11) <= sys.version_info[:2] < (3, 14):
        errors.append("unsupported Python version")
    try:
        compatible = url.endswith("/v1")
        with open_request(
            urllib.request.Request(
                url + ("/models" if compatible else "/api/tags"), headers=headers(url)
            ),
            timeout=5,
        ) as response:
            body = json.load(response)
        names = (
            [m["id"] for m in body["data"]]
            if compatible
            else [m["name"] for m in body["models"]]
        )
        report["available_models"] = names
        if model not in names:
            errors.append("requested model unavailable")
    except Exception as exc:
        errors.append(str(exc))
    try:
        out.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=out):
            pass
        report["output_directory"] = str(Path(out).resolve())
        if encoder:
            from sentence_transformers import SentenceTransformer

            report["embedding_dimensions"] = int(
                SentenceTransformer(
                    encoder, local_files_only=True, device="cpu"
                ).get_sentence_embedding_dimension()
            )
    except Exception as exc:
        errors.append(str(exc))
    report["errors"] = errors
    return report
