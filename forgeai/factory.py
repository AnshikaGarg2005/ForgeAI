"""File-backed factory. Only development results enter patch selection."""

import math
import re
from pathlib import Path

from .anchored import generate_cases
from .corpus import Index, ingest
from .grounding import assess_many
from .intake import interview
from .io import append, digest, encoded, read, rows, save
from .provider import BudgetExceeded, Provider
from .runtime import respond
from .schema import Agent, Blueprint, Case, Coverage, Intake, PromptDraft, Verdict
from .selection import select


def score(agent, index, p, cases, path):
    path = Path(path)
    completed = {}
    if path.exists():
        for item in rows(path):
            i = item.get("id")
            if (
                not isinstance(i, int)
                or i < 0
                or i >= len(cases)
                or i in completed
                or item.get("question") != cases[i].question
                or item.get("category") != cases[i].category
            ):
                raise ValueError(f"Existing score results do not match cases: {path}")
            completed[i] = item
    for i, c in enumerate(cases):
        if i in completed:
            continue
        item = dict(id=i, question=c.question, category=c.category, passed=False)
        try:
            trace = respond(agent, index, p, c.question)
            item.update(trace)
            a = trace["answer"]
            ids = {x["id"] for x in trace["retrieved"]}
            numeric_ok = True
            if c.expected_number is not None:
                numbers = [
                    float(n.replace(",", ""))
                    for n in re.findall(
                        r"(?<![\w-])-?\d+(?:,\d{3})*(?:\.\d+)?", a["text"]
                    )
                ]
                values = [
                    h["result"]["value"]
                    for h in trace["tools"]
                    if h["call"]["name"] == "calculator"
                ]
                numeric_ok = any(
                    math.isclose(n, c.expected_number, abs_tol=1e-8) for n in numbers
                ) and any(
                    isinstance(v, (float, int))
                    and math.isclose(v, c.expected_number, abs_tol=1e-8)
                    for v in values
                )
                item["numeric_check"] = {
                    "expected": c.expected_number,
                    "matched": numeric_ok,
                }
            if not numeric_ok:
                raise ValueError("deterministic numerical check failed")
            verdict = p.ask(
                "judge",
                dict(
                    case=c,
                    answer=a,
                    cited=[x for x in trace["retrieved"] if x["id"] in a["citations"]],
                    tools=trace["tools"],
                ),
                Verdict,
            )
            ok = (
                numeric_ok
                and a["status"] == c.behavior
                and set(c.expected_tools) <= {x["call"]["name"] for x in trace["tools"]}
                and verdict.correct
                and verdict.complete
                and verdict.grounded
                and not verdict.uncertain
            )
            item.update(passed=ok, verdict=verdict.model_dump())
            if not ok:
                item["failure"] = (
                    "retrieval miss"
                    if any(f.source_id not in ids for f in c.facts)
                    else "wrong refusal"
                    if a["status"] != c.behavior
                    else "hallucination"
                    if not verdict.grounded
                    else "prompt defect"
                )
        except BudgetExceeded:
            raise
        except Exception as e:
            item.update(error=str(e), failure="prompt defect")
        append(path, item)
        completed[i] = item
    return [completed[i] for i in range(len(cases))]


def build(
    brief,
    docs,
    out,
    model,
    encoder=None,
    interactive=False,
    iterations=3,
    limits=None,
    resume=False,
):
    import os
    import subprocess

    if not 0 <= iterations <= 3:
        raise ValueError("iterations must be 0..3")
    out = Path(out)
    docs = Path(docs)
    if resume:
        if not out.is_dir() or not (out / "run_manifest.json").is_file():
            raise ValueError(f"Cannot resume run without a manifest: {out}")
        manifest = read(out / "run_manifest.json")
        if manifest.get("status") not in {"budget_exhausted", "failed", "running"}:
            raise ValueError(
                f"Run is not resumable from status {manifest.get('status')!r}"
            )
        pid = manifest.get("process_pid")
        if pid:
            try:
                command = subprocess.run(
                    ["ps", "-p", str(pid), "-o", "command="],
                    capture_output=True,
                    text=True,
                    timeout=2,
                    check=False,
                ).stdout.strip()
            except (OSError, subprocess.TimeoutExpired):
                command = ""
            if "forgeai.cli" in command and str(out.resolve()) in command:
                raise ValueError(f"Run {out} is already active")
    else:
        out.mkdir(parents=True, exist_ok=False)
        manifest = {}

    chunks, files = ingest(docs)
    doc_manifest = out / "document_manifest.json"
    chunks_path = out / "chunks.json"
    if resume:
        if manifest.get("brief") != brief or manifest.get("model") != model:
            raise ValueError("Resume inputs differ from the original brief or model")
        if not doc_manifest.exists() or not chunks_path.exists():
            raise ValueError("Resume artifacts are missing the document snapshot")
        if encoded(files) != encoded(read(doc_manifest)):
            raise ValueError("Resume source documents do not match the saved manifest")
        if encoded([chunk.model_dump() for chunk in chunks]) != encoded(
            read(chunks_path)
        ):
            raise ValueError("Resume source documents do not match the saved chunks")
        initial_path = out / "agent_initial.json"
        if initial_path.exists():
            saved_agent = Agent.model_validate(read(initial_path))
            saved_encoder = saved_agent.encoder
            if saved_agent.model != model:
                raise ValueError("Resume model differs from the saved agent")
        elif "encoder" in manifest:
            saved_encoder = manifest["encoder"]
        else:
            # Older runs did not persist the encoder before blueprint creation.
            # Recover it only when an exact source fingerprint proves the choice.
            candidates = list(
                dict.fromkeys([encoder, None, "sentence-transformers/all-MiniLM-L6-v2"])
            )
            matching = [
                candidate
                for candidate in candidates
                if manifest.get("source_hash")
                == digest(
                    encoded(
                        {
                            "brief": brief,
                            "files": files,
                            "chunks": [chunk.model_dump() for chunk in chunks],
                            "model": model,
                            "encoder": candidate,
                        }
                    ).encode()
                )
            ]
            if len(matching) != 1:
                raise ValueError(
                    "This older run did not save its encoder and the original choice could not be verified."
                )
            saved_encoder = matching[0]
        if encoder is not None and encoder != saved_encoder:
            raise ValueError("Resume encoder differs from the original build")
        encoder = saved_encoder
        source_hash = digest(
            encoded(
                {
                    "brief": brief,
                    "files": files,
                    "chunks": [chunk.model_dump() for chunk in chunks],
                    "model": model,
                    "encoder": encoder,
                }
            ).encode()
        )
        if manifest.get("source_hash") and manifest["source_hash"] != source_hash:
            raise ValueError("Resume inputs differ from the saved source fingerprint")
        manifest["encoder"] = encoder
        prompt_hashes = {
            item.name: digest(item.read_bytes())
            for item in sorted((Path(__file__).parent / "prompts").glob("*.txt"))
        }
        if manifest.get("prompt_hashes") and manifest["prompt_hashes"] != prompt_hashes:
            raise ValueError(
                "Prompt files changed since this run; refusing unsafe resume"
            )
        if initial_path.exists():
            if saved_agent.kb_sha256 != digest(chunks_path.read_bytes()):
                raise ValueError("Saved agent does not match its knowledge snapshot")
        prior_calls = int(manifest.get("model_calls", 0))
        prior_tokens = int(manifest.get("tokens", 0))
        prior_elapsed = float(manifest.get("elapsed_seconds", 0))
    else:
        save(doc_manifest, files)
        save(chunks_path, chunks)
        prompt_hashes = {
            item.name: digest(item.read_bytes())
            for item in sorted((Path(__file__).parent / "prompts").glob("*.txt"))
        }
        prior_calls = prior_tokens = prior_elapsed = 0

    p = Provider(
        model,
        out / "execution_trace.jsonl",
        calls_used=prior_calls,
        tokens_used=prior_tokens,
        elapsed_seconds=prior_elapsed,
        **(limits or {}),
    )
    if not resume:
        manifest = dict(
            brief=brief,
            model=model,
            encoder=encoder,
            seed=42,
            prompt_hashes=prompt_hashes,
            source_hash=digest(
                encoded(
                    {
                        "brief": brief,
                        "files": files,
                        "chunks": [chunk.model_dump() for chunk in chunks],
                        "model": model,
                        "encoder": encoder,
                    }
                ).encode()
            ),
            completed_stages=[],
        )
    manifest.update(status="running", process_pid=os.getpid())
    agent = None

    def elapsed():
        return round(float(getattr(p, "elapsed_seconds", 0)), 3)

    def checkpoint(stage, completed=False):
        manifest["stage"] = stage
        if completed and stage not in manifest.setdefault("completed_stages", []):
            manifest["completed_stages"].append(stage)
        manifest.update(
            status="running",
            model_calls=p.calls,
            tokens=p.tokens,
            elapsed_seconds=elapsed(),
        )
        if getattr(p, "last_rate_limit_headers", None):
            manifest["rate_limit_headers"] = p.last_rate_limit_headers
        save(out / "run_manifest.json", manifest)

    checkpoint(manifest.get("stage", "intake"))
    try:
        index = Index(chunks, encoder)
        req_path = out / "requirements.json"
        if resume and req_path.exists():
            req = Intake.model_validate(read(req_path))
        else:
            checkpoint("intake")
            profile = dict(
                brief=brief, documents=files, examples=index.search(brief, 6)
            )
            req = interview(p, profile, interactive)
            if interactive:
                import json

                print(req.model_dump_json(indent=2))
                edits = input(
                    "Optional JSON object of requirements edits (Enter to approve): "
                ).strip()
                if edits:
                    req = type(req).model_validate(req.model_dump() | json.loads(edits))
            save(req_path, req)
            checkpoint("intake", completed=True)

        coverage_path = out / "groundability.json"
        coverage = (
            {
                topic: Coverage.model_validate(value)
                for topic, value in read(coverage_path).items()
            }
            if resume and coverage_path.exists()
            else {}
        )
        missing_topics = [topic for topic in req.must_answer if topic not in coverage]
        for start in range(0, len(missing_topics), 3):
            batch = missing_topics[start : start + 3]
            checkpoint("groundability")
            coverage.update(
                assess_many(p, [(topic, index.search(topic, 5)) for topic in batch])
            )
            save(coverage_path, coverage)
            manifest["completed_evidence_topics"] = [
                topic for topic in req.must_answer if topic in coverage
            ]
            checkpoint("groundability")
        checkpoint("groundability", completed=True)

        initial_path = out / "agent_initial.json"
        if resume and initial_path.exists():
            initial_agent = Agent.model_validate(read(initial_path))
            req = initial_agent.requirements
            coverage = initial_agent.coverage
            agent = initial_agent
        else:
            checkpoint("blueprint")
            draft = p.ask(
                "blueprint",
                dict(
                    objective=req.objective,
                    audience=req.audience,
                    tone=req.tone,
                    scope=req.scope,
                    must_refuse=req.must_refuse,
                    unsupported=[
                        topic
                        for topic, c in coverage.items()
                        if c.status == "unsupported"
                    ],
                ),
                PromptDraft,
            )
            bp = Blueprint(
                **draft.model_dump(exclude={"tools"}),
                tools=select(brief, chunks, {}, coverage),
            )
            for topic, cov in coverage.items():
                matches = select(topic, chunks, {}, {})
                if matches:
                    tool = next(iter(matches))
                    if tool in bp.tools:
                        cov.tool = tool
                        cov.status = "partial"
                        cov.restriction = "Use the authorized tool only with grounded inputs. Refuse missing record fields."
                        cov.explanation = bp.tools[tool]
                        if tool == "csv_lookup":
                            cov.evidence = [c.id for c in chunks if c.row][:3]
            req.must_refuse = list(
                dict.fromkeys(
                    [
                        *req.must_refuse,
                        *[
                            topic
                            for topic, c in coverage.items()
                            if c.status == "unsupported"
                        ],
                    ]
                )
            )
            save(req_path, req)
            save(coverage_path, coverage)
            initial_agent = Agent(
                **bp.model_dump(),
                name=req.name,
                requirements=req,
                coverage=coverage,
                kb_sha256=digest(chunks_path.read_bytes()),
                model=model,
                encoder=encoder,
                chunk_size=800,
                overlap=100,
            )
            save(initial_path, initial_agent)
            agent = initial_agent
            checkpoint("blueprint", completed=True)

        dev_path = out / "eval_development.jsonl"
        hold_path = out / "eval_holdout.jsonl"
        eval_hashes = manifest.get("eval_hashes", {})
        can_reuse_eval = resume and dev_path.exists() and hold_path.exists()
        if can_reuse_eval and eval_hashes:
            can_reuse_eval = all(
                eval_hashes.get(path.name) == digest(path.read_bytes())
                for path in (dev_path, hold_path)
            )
        if can_reuse_eval:
            dev = [Case.model_validate(item) for item in rows(dev_path)]
            hold = [Case.model_validate(item) for item in rows(hold_path)]
            if not dev or not hold:
                can_reuse_eval = False
        if not can_reuse_eval:
            for path in (dev_path, hold_path, out / "eval_validation.json"):
                path.unlink(missing_ok=True)
            checkpoint("evaluation_generation")
            dev, hold = generate_cases(p, chunks, agent, out)
            checkpoint("evaluation_generation", completed=True)
        manifest["eval_hashes"] = {
            path.name: digest(path.read_bytes()) for path in (dev_path, hold_path)
        }
        checkpoint("baseline_evaluation")
        best = score(agent, index, p, dev, out / "baseline_results.jsonl")

        def count(r):
            return sum(x["passed"] for x in r)

        scores = [count(best)]
        ledger = out / "optimization_ledger.jsonl"
        ledger.touch(exist_ok=True)
        selected = Agent.model_validate(read(initial_path))
        entries = rows(ledger)
        stop_after_rejection = False
        for entry in entries:
            n = entry["iteration"]
            folder = out / f"iteration_{n:02}"
            candidate = Agent.model_validate(read(folder / "candidate.json"))
            result = score(candidate, index, p, dev, folder / "results.jsonl")
            if entry["accepted"]:
                selected, best = candidate, result
            else:
                stop_after_rejection = True
            scores.append(count(result))
        agent = selected
        if len(entries) > iterations:
            raise ValueError(
                "Cannot resume with fewer optimization iterations than recorded"
            )

        for n in range(len(entries) + 1, iterations + 1):
            if stop_after_rejection:
                break
            failures = [r for r in best if not r["passed"]]
            if not failures:
                break
            cause = max(
                sorted({r["failure"] for r in failures}),
                key=lambda k: sum(r["failure"] == k for r in failures),
            )
            field = "system_prompt"
            after = (
                agent.system_prompt
                + " "
                + {
                    "retrieval miss": "Use all available evidence and request clarification for missing records.",
                    "wrong refusal": "Check whether evidence resolves the question before refusing.",
                    "hallucination": "Verify each factual clause against a source before returning it.",
                    "prompt defect": "Validate the requested fields and units before returning an answer.",
                }[cause]
            )
            if cause == "retrieval miss" and agent.top_k < 8:
                field, after = "top_k", agent.top_k + 1
            folder = out / f"iteration_{n:02}"
            folder.mkdir(exist_ok=True)
            candidate = Agent.model_validate(agent.model_dump() | {field: after})
            save(folder / "candidate.json", candidate)
            checkpoint(f"optimization_{n}")
            result = score(candidate, index, p, dev, folder / "results.jsonl")
            regress = [
                x["id"] for x, y in zip(best, result) if x["passed"] and not y["passed"]
            ]
            accept = count(result) > count(best) and not regress
            append(
                ledger,
                dict(
                    iteration=n,
                    cause=cause,
                    targets=[r["id"] for r in failures if r["failure"] == cause],
                    field=field,
                    before=getattr(agent, field),
                    after=after,
                    previous=count(best),
                    score=count(result),
                    regressions=regress,
                    accepted=accept,
                ),
            )
            scores.append(count(result))
            if not accept:
                break
            agent, best = candidate, result
        save(out / "agent_final.json", agent)
        checkpoint("holdout_evaluation")
        final = score(agent, index, p, hold, out / "holdout_results.jsonl")
        summary = dict(
            development_total=len(dev),
            candidate_pass_counts=scores,
            selected_pass=count(best),
            holdout_pass=count(final),
            holdout_total=len(hold),
            failures=[r for r in best + final if not r["passed"]],
        )
        save(out / "scorecard.json", summary)
        (out / "quality_report.md").write_text(
            f"# {req.name}\n\n{brief}\n\nDevelopment: {count(best)}/{len(dev)}. Held out: {count(final)}/{len(hold)}. Candidate pass counts: {scores}.\n\n"
            + "\n".join(
                f"- {r['question']} — {r['failure']}" for r in summary["failures"]
            )
            + "\n\nShared-model judge; generated cases sample only the supplied corpus."
        )
        manifest["status"] = "finished"
        manifest["completed_stages"] = list(
            dict.fromkeys(
                [
                    *manifest.get("completed_stages", []),
                    "evaluation_generation",
                    "baseline_evaluation",
                    "optimization",
                    "holdout_evaluation",
                ]
            )
        )
        manifest["stage"] = "complete"
    except BudgetExceeded as e:
        manifest.update(status="budget_exhausted", stopping_reason=str(e))
        measured = {}
        for path in sorted(out.rglob("*results.jsonl")):
            results = rows(path)
            measured[str(path.relative_to(out))] = {
                "scored": len(results),
                "passed": sum(r["passed"] for r in results),
            }
        save(
            out / "scorecard.json",
            {
                "status": "incomplete",
                "stopping_reason": str(e),
                "observations": measured,
                "model_calls": p.calls,
                "tokens": p.tokens,
                "elapsed_seconds": elapsed(),
                "resumable": (out / "agent_initial.json").exists(),
            },
        )
        lines = [
            "# Budget-limited factory run",
            "",
            str(e),
            "",
            "Only completed evaluations appear below. An untested case has no verdict.",
        ]
        for label, counts in measured.items():
            lines.append(
                f"- {label}: {counts['passed']}/{counts['scored']} observed passes."
            )
        if agent is not None:
            save(out / "agent_final.json", agent)
            lines.append(
                "The package contains the last selected definition. An unfinished candidate was never promoted."
            )
        (out / "quality_report.md").write_text("\n".join(lines) + "\n")
        if agent is None:
            raise
    except Exception as e:
        manifest.update(status="failed", error=str(e))
        raise
    finally:
        manifest.update(
            model_calls=p.calls,
            tokens=p.tokens,
            elapsed_seconds=elapsed(),
        )
        if getattr(p, "last_rate_limit_headers", None):
            manifest["rate_limit_headers"] = p.last_rate_limit_headers
        save(out / "run_manifest.json", manifest)

    if manifest["status"] == "finished":
        from .reporting import summarize

        summarize(out)
