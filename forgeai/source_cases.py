"""Grounded question construction from section, sentence and table boundaries."""

import re
from pathlib import Path

from .schema import Fact


def section_cases(chunks, add):
    for c in chunks:
        if c.row:
            continue
        lines = c.text.splitlines()
        heading = None
        start = None
        offset = 0

        def emit(end):
            if start is None or not heading:
                return
            span = c.text[start:end].strip()
            if span and len(span.split()) >= 4 and re.search(r"[.!?]", span):
                label = Path(c.source).stem.replace("_", " ")
                question = (
                    f"What does the {heading.strip('# ')} section of {label} say?"
                )
                add("direct", question, [Fact(source_id=c.id, quote=span)])

        for line in lines:
            stripped = line.strip()
            if (
                0 < len(stripped.split()) <= 5
                and stripped
                and (stripped.startswith("#") or stripped[0].isupper())
                and (
                    stripped.startswith("#")
                    or not re.search(r"[.!?,;:]|\b(and|the|of|to|for)$", stripped, re.I)
                )
            ):
                emit(offset)
                heading = stripped
                start = offset + len(line) + 1
            offset += len(line) + 1
        emit(len(c.text))


def cloze_cases(chunks, units, add):
    sources = {c.id: c for c in chunks}
    pattern = r"\b(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)\b"
    for f in units:
        sentence = " ".join(f.quote.split())
        m = re.search(pattern, sentence, re.I)
        if m:
            masked = sentence[: m.start()] + "[amount]" + sentence[m.end() :]
            add(
                "direct",
                f"In {Path(sources[f.source_id].source).stem}, what amount fills the blank in “{masked}”?",
                [f],
            )
