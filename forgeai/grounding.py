"""Evidence-backed coverage decisions for one or more requirements."""

import re
from typing import Literal

from .schema import Coverage, Record


class EvidenceDecision(Record):
    relevance: Literal["direct", "related", "absent"]
    passage_number: int
    reason: str


class EvidenceBatchItem(EvidenceDecision):
    topic_index: int


class EvidenceBatch(Record):
    items: list[EvidenceBatchItem]


def _passages(hits):
    passages = []
    for hit in hits:
        for part in re.split(r"(?<=[.!?])\s+", hit["text"]):
            lines = part.splitlines()
            while (
                len(lines) > 1
                and len(lines[0].split()) <= 6
                and not re.search(r"[.!?]", lines[0])
                and lines[1][:1].isupper()
            ):
                lines.pop(0)
            text = " ".join(lines).strip()
            if text:
                passages.append((hit["id"], text))
    return passages


_GENERIC = set(
    "the a an how to can does do whether are is covered coverage explain tell employees help requester requested get give provide about for staff what requirements has under any information understanding understand regarding of our users user need assistant must answer policy supplied document documents and or".split()
)


def _words(text):
    return {
        word.rstrip("s")
        for word in re.findall(r"[a-z]{3,}", text.lower())
        if word not in _GENERIC
    }


def _uncertain(reason):
    return Coverage(
        status="uncertain",
        evidence=[],
        explanation=reason,
        restriction="Require direct evidence before answering.",
    )


def _coverage(topic, passages, decision):
    hit = (
        passages[decision.passage_number - 1]
        if 1 <= decision.passage_number <= len(passages)
        else None
    )
    status = {
        "direct": "supported",
        "related": "partial",
        "absent": "unsupported",
    }[decision.relevance]
    if not any(_words(topic) & _words(text) for _, text in passages):
        status = "unsupported"
        decision.reason = "No passage identifies the requested subject. Similarity alone is insufficient."
    if status != "unsupported" and not hit:
        status = "uncertain"
    return Coverage(
        status=status,
        evidence=[hit[0]] if hit and status in {"supported", "partial"} else [],
        explanation=decision.reason,
        restriction="Answer only details explicitly present in retrieved evidence."
        if status != "unsupported"
        else "Refuse this topic unless new authorized evidence is supplied.",
    )


def assess(provider, topic, hits):
    """Single-topic reference path used by focused tests and diagnostics."""
    passages = _passages(hits)
    if not passages:
        return _uncertain("No source retrieved.")
    decision = provider.ask(
        "evidence",
        {
            "requested_topic": topic,
            "numbered_passages": [
                f"{i + 1}. {text}" for i, (_, text) in enumerate(passages)
            ],
        },
        EvidenceDecision,
    )
    return _coverage(topic, passages, decision)


def assess_many(provider, topics_and_hits):
    """Assess a small group in one call; each topic uses only its own passages."""
    prepared = []
    for topic_index, (topic, hits) in enumerate(topics_and_hits):
        passages = _passages(hits)
        prepared.append((topic_index, topic, passages))

    request_topics = [
        {
            "topic_index": topic_index,
            "requested_topic": topic,
            "numbered_passages": [
                f"{i + 1}. {text}" for i, (_, text) in enumerate(passages)
            ],
        }
        for topic_index, topic, passages in prepared
        if passages
    ]
    if not request_topics:
        return {topic: _uncertain("No source retrieved.") for _, topic, _ in prepared}

    response = provider.ask("evidence_batch", {"topics": request_topics}, EvidenceBatch)
    by_index = {}
    duplicates = set()
    valid_indexes = {item[0] for item in prepared}
    for item in response.items:
        if item.topic_index not in valid_indexes or item.topic_index in by_index:
            duplicates.add(item.topic_index)
        else:
            by_index[item.topic_index] = item

    findings = {}
    for topic_index, topic, passages in prepared:
        decision = by_index.get(topic_index)
        if not passages:
            findings[topic] = _uncertain("No source retrieved.")
        elif decision is None or topic_index in duplicates:
            findings[topic] = _uncertain(
                "The batched evidence response omitted or duplicated this topic."
            )
        else:
            findings[topic] = _coverage(topic, passages, decision)
    return findings
