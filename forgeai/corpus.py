"""Portable chunk snapshots. Source files are never consulted by the chat runner."""

import csv
import math
import re
from collections import Counter
from pathlib import Path

from pypdf import PdfReader

from .io import digest, encoded
from .schema import Chunk


def terms(s):
    return re.findall(r"[^\W_]+(?:[-_][^\W_]+)*", s.casefold())


def sections(path):
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        pdf = PdfReader(path)
        if pdf.is_encrypted:
            raise ValueError("encrypted PDF")
        for n, page in enumerate(pdf.pages, 1):
            yield f"page {n}", page.extract_text() or "", None
    elif suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, strict=True)
            if not reader.fieldnames or len(set(reader.fieldnames)) != len(
                reader.fieldnames
            ):
                raise ValueError("missing or duplicate CSV headers")
            for n, row in enumerate(reader, 2):
                if None in row or None in row.values():
                    raise ValueError(f"invalid CSV record {n}")
                yield f"record {n}", encoded(row), row
    elif suffix in {".txt", ".md"}:
        for n, part in enumerate(
            re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig")), 1
        ):
            yield f"paragraph {n}", part, None
    else:
        raise ValueError("unsupported format")


def ingest(folder: Path, size=800, overlap=100):
    if not folder.is_dir() or not 0 <= overlap < size:
        raise ValueError("invalid corpus directory or chunk bounds")
    chunks = []
    manifest = []
    seen = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        name = path.relative_to(folder).as_posix()
        entry = {"source": name}
        manifest.append(entry)
        try:
            if path.stat().st_size > 30_000_000:
                raise ValueError("30 MB file limit")
            h = digest(path.read_bytes())
            entry["sha256"] = h
            if h in seen:
                entry.update(status="duplicate", original=seen[h])
                continue
            group = []
            for loc, raw, row in sections(path):
                s = raw.strip()
                for start in range(0, len(s), len(s) + 1 if row else size - overlap):
                    part = s if row else s[start : start + size]
                    cid = digest(encoded([name, loc, start, part]).encode())[:16]
                    group.append(
                        Chunk(id=cid, source=name, location=loc, text=part, row=row)
                    )
                    if row or start + size >= len(s):
                        break
            if not group:
                raise ValueError("no extractable text")
            chunks.extend(group)
            seen[h] = name
            entry.update(status="indexed", chunks=len(group))
        except Exception as e:
            entry.update(status="error", reason=str(e))
    return chunks, manifest


class Index:
    def __init__(self, chunks, encoder=None):
        self.chunks = chunks
        if not chunks:
            raise ValueError("no indexable evidence")
        self.words = [Counter(terms(c.text + " " + c.source)) for c in chunks]
        self.df = Counter(t for w in self.words for t in w)
        self.avg = sum(map(lambda w: sum(w.values()), self.words)) / len(chunks) or 1
        self.encoder = None
        if encoder:
            from sentence_transformers import SentenceTransformer

            self.encoder = SentenceTransformer(
                encoder, local_files_only=True, device="cpu"
            )
            self.vec = self.encoder.encode(
                [c.text for c in chunks], normalize_embeddings=True
            )

    def search(self, query, k):
        lexical = []
        for w in self.words:
            score = 0
            for t in set(terms(query)):
                f = w[t]
                if f:
                    idf = math.log1p(
                        (len(self.words) - self.df[t] + 0.5) / (self.df[t] + 0.5)
                    )
                    score += (
                        idf
                        * f
                        * 2.2
                        / (f + 1.2 * (0.25 + 0.75 * sum(w.values()) / self.avg))
                    )
            lexical.append(score)
        rankings = [
            sorted(
                (i for i, s in enumerate(lexical) if s > 0), key=lambda i: -lexical[i]
            )
        ]
        dense = None
        if self.encoder is not None:
            dense = self.vec @ self.encoder.encode(query, normalize_embeddings=True)
            rankings.append(sorted(range(len(dense)), key=lambda i: -dense[i]))
        fused = Counter()
        for order in rankings:
            for rank, i in enumerate(order, 1):
                fused[i] += 1 / (60 + rank)
        return [
            dict(
                **self.chunks[i].model_dump(exclude={"row"}),
                bm25=lexical[i],
                dense=float(dense[i]) if dense is not None else None,
                rrf=s,
            )
            for i, s in fused.most_common(k)
        ]
