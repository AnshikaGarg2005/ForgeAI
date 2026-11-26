import hashlib
import json
from pathlib import Path

from pydantic import BaseModel


def native(obj):
    if isinstance(obj, BaseModel):
        return obj.model_dump()
    if isinstance(obj, Path):
        return str(obj)
    raise TypeError(type(obj).__name__)


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, default=native)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, obj):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False, default=native) + "\n",
        encoding="utf8",
    )
    tmp.replace(path)


def append(path, obj):
    with path.open("a", encoding="utf8") as f:
        f.write(encoded(obj) + "\n")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line]
