"""Add explicit capability requirements missed by the model's tool proposal."""

import re


def select(brief, chunks, proposed, coverage):
    chosen = {
        k: v
        for k, v in proposed.items()
        if any(
            c.tool == k and c.status in ("partial", "supported")
            for c in coverage.values()
        )
    }
    if any(c.row for c in chunks) and re.search(
        r"\b(look\s?up|search|match|find|filter|query)\b", brief, re.I
    ):
        chosen["csv_lookup"] = (
            "The brief requests record retrieval and the corpus contains structured records."
        )
    if re.search(
        r"\b(calculate|compute|multiply|divide|sum|arithmetic)\b", brief, re.I
    ):
        chosen["calculator"] = "The brief explicitly requests arithmetic."
    if re.search(r"current weather|weather forecast|current temperature", brief, re.I):
        chosen["weather"] = "The brief requests current meteorological observations."
    if re.search(r"current date|today.s date", brief, re.I):
        chosen["current_date"] = "The requester needs the current date."
    return chosen
