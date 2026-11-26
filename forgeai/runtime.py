import re

from .corpus import Index
from .io import digest, read
from .schema import Agent, Answer, Chunk, Decision, ToolCall
from .tools import ARGS, execute


def load(path):
    agent = Agent.model_validate(read(path))
    kb = path.parent / agent.kb
    if digest(kb.read_bytes()) != agent.kb_sha256:
        raise ValueError("snapshot hash mismatch")
    chunks = [Chunk.model_validate(c) for c in read(kb)]
    sources = {
        d["source"]
        for d in read(path.parent / agent.manifest)
        if d["status"] == "indexed"
    }
    if any(c.source not in sources for c in chunks):
        raise ValueError("unknown source")
    return agent, Index(chunks, agent.encoder)


def respond(agent, index, provider, question):
    hits = index.search(question, agent.top_k)
    history = []
    ids = {c["id"] for c in hits}
    if "csv_lookup" in agent.tools:
        for chunk in index.chunks:
            for col, value in (chunk.row or {}).items():
                if not re.search(r"(^|_)id($|_)|sku|code", col, re.I) or not value:
                    continue
                if re.search(r"(?<!\w)" + re.escape(value) + r"(?!\w)", question, re.I):
                    call = ToolCall(
                        name="csv_lookup",
                        arguments={
                            "source": chunk.source,
                            "column": col,
                            "value": value,
                        },
                    )
                    result = execute(call, agent.tools, index.chunks)
                    history.append(
                        {"call": call.model_dump(), "result": result.model_dump()}
                    )
                    ids.update(result.citations)
                    break
            if len(history) >= 5:
                break
    for _ in range(4):
        payload = dict(
            question=question,
            instructions=agent.system_prompt,
            restrictions=[
                topic
                for topic, c in agent.coverage.items()
                if c.status == "unsupported"
            ],
            evidence=[
                {"id": h["id"], "source": h["source"], "text": h["text"]} for h in hits
            ],
            tools={k: ARGS[k].model_json_schema() for k in agent.tools},
            history=history,
        )
        arithmetic = bool(
            re.search(
                r"\b(calculate|subtotal|total|multiply|divide|sum|cost of)\b",
                question,
                re.I,
            )
        )
        remaining = set(agent.tools) - {h["call"]["name"] for h in history}
        if not arithmetic:
            remaining.discard("calculator")
        if not history and not arithmetic and remaining <= {"csv_lookup"}:
            # No record identifier or calculation was requested. Retrieval can
            # still resolve a catalogue description; avoid an empty tool turn.
            if not hits:
                remaining.discard("csv_lookup")
        if not remaining:
            d = Decision(answer=provider.ask("answer", payload, Answer))
        else:
            d = provider.ask("runtime", payload, Decision)
        if d.answer:
            if set(d.answer.citations) - ids:
                raise ValueError("citation outside retrieved evidence")
            if d.answer.status == "answer" and not (d.answer.citations or history):
                raise ValueError("unsupported output")
            return dict(answer=d.answer.model_dump(), retrieved=hits, tools=history)
        result = execute(d.call, agent.tools, index.chunks)
        history.append(dict(call=d.call.model_dump(), result=result.model_dump()))
        ids.update(result.citations)
    raise ValueError("tool call limit")
