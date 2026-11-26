"""Clarify requester preferences separately from facts in a knowledge base."""

import re

from .schema import Intake


def interview(provider, profile, interactive=False):
    req = provider.ask("intake", profile, Intake)
    # The model drafts domain requirements. Requester choices have a closed
    # vocabulary here so a document lookup cannot become an interview question.
    if req.name.strip().casefold() in {"unspecified", "unknown", ""}:
        req.name = req.audience.title() + " Assistant"
    # Small models sometimes concatenate earlier capabilities repeatedly.
    if all(
        t.strip().lower() in {"must_answer", "unknown", "unspecified", "n/a", "topics"}
        for t in req.must_answer
    ):
        req.must_answer = [
            t.strip()
            for t in re.split(
                r"[.;]|,\s*(?:and )?(?=match|calculate|compute|look|explain)",
                profile["brief"],
                flags=re.I,
            )
            if t.strip()
        ][:15]
    kept = []
    for topic in req.must_answer:
        tokens = set(topic.lower().split()) - {"how", "to", "and", "the", "explain"}
        if tokens and not any(tokens <= seen for _, seen in kept):
            kept.append((topic, tokens))
    if kept:
        req.must_answer = [topic for topic, _ in kept]
    brief = profile.get("brief", "")
    audience = re.match(
        r"\s*(?:help|assist|enable)\s+(.{2,90}?)\s+(?:to\s+)?(?:understand|look up|find|book|manage|navigate|track|compare|learn)\b",
        brief,
        re.I,
    )
    if audience:
        req.audience = audience.group(1).strip()
    questions = []
    if req.audience.strip().casefold() in {"unspecified", "unknown", ""}:
        questions.append(("audience", "Who will use this assistant?"))
    if req.tone.strip().casefold() in {"unspecified", "unknown", ""}:
        questions.append(("tone", "What tone should it use?"))
    req.questions = [q for _, q in questions]
    req.assumptions = []
    for field, question in questions:
        answer = input(question + " ").strip() if interactive else ""
        default = "requester" if field == "audience" else "clear and professional"
        setattr(req, field, answer or default)
        if not answer:
            req.assumptions.append(f"Default {field}: {default}")
    req.must_refuse = list(
        dict.fromkeys(
            [*req.must_refuse, "Requests without sufficient authorized evidence"]
        )
    )
    return req
