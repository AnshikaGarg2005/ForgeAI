"""Software-only tests: scripted responses carry no semantic performance claim."""

import pytest

from forgeai import factory
from forgeai.io import read, rows
from forgeai.provider import BudgetExceeded, Provider
from forgeai.runtime import load
from forgeai.schema import (
    Answer,
    Audit,
    Blueprint,
    Intake,
    Verdict,
)


class Script:
    def __init__(self, *args, **kwargs):
        self.calls = self.tokens = 0
        self.n = 0
        self.elapsed_seconds = 0

    def ask(self, stage, data, schema):
        self.calls += 1
        if stage == "intake":
            return Intake(
                name="Lab",
                objective="booking",
                scope="lab",
                audience="members",
                tone="neutral",
                must_answer=["booking"],
                must_refuse=["medical"],
                questions=[],
                assumptions=[],
                output_expectations="cited",
            )
        if stage == "evidence_batch":
            return schema(
                items=[
                    {
                        "topic_index": topic["topic_index"],
                        "relevance": "direct",
                        "passage_number": 1,
                        "reason": "fixture",
                    }
                    for topic in data["topics"]
                ]
            )
        if stage == "evidence":
            return schema(relevance="direct", passage_number=1, reason="fixture")
        if stage == "audit":
            return schema(valid=True, reason="fixture")
        if stage == "blueprint":
            return Blueprint(
                system_prompt="Answer booking questions from sources.",
                top_k=2,
                tools={"weather": "irrelevant"},
            )
        if stage == "anchored_questions":
            import hashlib

            return schema(
                items=[
                    {
                        "index": f["index"],
                        "question": "Booking "
                        + hashlib.sha256(f["fact"].encode()).hexdigest()
                        + "?",
                    }
                    for f in data["facts"]
                ]
            )
        if stage == "answer":
            return Answer(
                status="answer",
                text="Booking",
                citations=[e["id"] for e in data["evidence"][:1]],
            )
        if stage == "edge_cases":
            return schema(
                items=[
                    {"category": "ambiguous", "question": "Which booking did I mean?"},
                    {
                        "category": "out_of_scope",
                        "question": "Can you transfer personal funds?",
                    },
                ]
            )
        if stage == "judge":
            return Verdict(
                grounded=True,
                correct=True,
                complete=True,
                uncertain=False,
                reason="test",
            )
        raise AssertionError(stage)


def test_unattended_full_loop(tmp_path, monkeypatch):
    docs = tmp_path / "docs"
    docs.mkdir()
    for n in range(2):
        (docs / f"{n}.md").write_text(
            " ".join(f"Lab booking rule {n} governs instrument {i}." for i in range(12))
        )
    out = tmp_path / "result"
    monkeypatch.setattr(factory, "Provider", Script)
    factory.build("booking", docs, out, "script")
    agent, index = load(out / "agent_final.json")
    assert not agent.tools and len(index.chunks) == 2
    assert len(rows(out / "eval_development.jsonl")) >= 20
    assert len(rows(out / "eval_holdout.jsonl")) == 5
    ledger = rows(out / "optimization_ledger.jsonl")
    assert len(ledger) == 1 and not ledger[0]["accepted"]
    assert read(out / "run_manifest.json")["status"] == "finished"
    (out / "chunks.json").write_text("[]")
    with pytest.raises(ValueError, match="hash"):
        load(out / "agent_final.json")


def test_batched_groundability_uses_one_validated_request():
    from forgeai.grounding import assess_many

    class Batch:
        calls = 0

        def ask(self, stage, data, schema):
            self.calls += 1
            assert stage == "evidence_batch"
            return schema(
                items=[
                    {
                        "topic_index": topic["topic_index"],
                        "relevance": "direct",
                        "passage_number": 1,
                        "reason": "subject appears in passage",
                    }
                    for topic in data["topics"]
                ]
            )

    provider = Batch()
    findings = assess_many(
        provider,
        [
            (
                "Leave policy",
                [{"id": "leave", "text": "Leave policy applies to staff."}],
            ),
            (
                "Travel rules",
                [{"id": "travel", "text": "Travel rules apply to staff."}],
            ),
            (
                "Claim deadlines",
                [{"id": "claims", "text": "Claim deadlines are listed here."}],
            ),
        ],
    )
    assert provider.calls == 1
    assert all(finding.status == "supported" for finding in findings.values())
    assert [finding.evidence for finding in findings.values()] == [
        ["leave"],
        ["travel"],
        ["claims"],
    ]


def test_budget_limited_build_resumes_without_repeating_completed_stages(
    tmp_path, monkeypatch
):
    docs = tmp_path / "docs"
    docs.mkdir()
    for n in range(2):
        (docs / f"{n}.md").write_text(
            " ".join(f"Lab booking rule {n} governs instrument {i}." for i in range(12))
        )
    out = tmp_path / "partial"

    class PauseAfterTwoAnswers(Script):
        answers = 0

        def ask(self, stage, data, schema):
            if stage == "answer":
                self.answers += 1
                if self.answers == 3:
                    raise BudgetExceeded("scripted pause")
            return super().ask(stage, data, schema)

    class ResumeProvider(Script):
        stages = []
        instances = []

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.instances.append(self)

        def ask(self, stage, data, schema):
            self.stages.append(stage)
            return super().ask(stage, data, schema)

    monkeypatch.setattr(factory, "Provider", PauseAfterTwoAnswers)
    factory.build("booking", docs, out, "script", iterations=1)
    assert len(rows(out / "baseline_results.jsonl")) == 2
    assert read(out / "run_manifest.json")["status"] == "budget_exhausted"

    monkeypatch.setattr(factory, "Provider", ResumeProvider)
    factory.build("booking", docs, out, "script", iterations=1, resume=True)
    assert not {"intake", "evidence_batch", "blueprint", "edge_cases"} & set(
        ResumeProvider.stages
    )
    assert len(rows(out / "baseline_results.jsonl")) == len(
        rows(out / "eval_development.jsonl")
    )
    assert len({item["id"] for item in rows(out / "baseline_results.jsonl")}) == len(
        rows(out / "baseline_results.jsonl")
    )
    assert read(out / "run_manifest.json")["status"] == "finished"


def test_early_resume_recovers_encoder_from_source_fingerprint(tmp_path, monkeypatch):
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "rules.md").write_text(
        "Booking rules govern all instrument appointments. Members book a slot in advance."
    )
    out = tmp_path / "early"
    real_index = factory.Index

    class IgnoreEncoderIndex:
        def __init__(self, chunks, encoder):
            self.inner = real_index(chunks, None)

        def search(self, query, k):
            return self.inner.search(query, k)

    class PauseBeforeBlueprint(Script):
        def ask(self, stage, data, schema):
            if stage == "evidence_batch":
                raise BudgetExceeded("pause before blueprint")
            return super().ask(stage, data, schema)

    monkeypatch.setattr(factory, "Index", IgnoreEncoderIndex)
    monkeypatch.setattr(factory, "Provider", PauseBeforeBlueprint)
    encoder = "sentence-transformers/all-MiniLM-L6-v2"
    with pytest.raises(BudgetExceeded, match="pause before blueprint"):
        factory.build("booking", docs, out, "script", encoder=encoder, iterations=0)
    manifest = read(out / "run_manifest.json")
    assert manifest["status"] == "budget_exhausted"
    assert not (out / "agent_initial.json").exists()
    # Simulate a pre-fix run, where the source fingerprint existed but the
    # encoder itself was not retained in the manifest.
    manifest.pop("encoder")
    factory.save(out / "run_manifest.json", manifest)
    monkeypatch.setattr(factory, "Provider", Script)
    factory.build("booking", docs, out, "script", iterations=0, resume=True)
    manifest = read(out / "run_manifest.json")
    assert manifest["status"] == "finished"
    assert manifest["encoder"] == encoder


def test_budget_before_network():
    with pytest.raises(BudgetExceeded):
        Provider("missing", calls=0).ask("audit", {}, Audit)


def test_iteration_cap(tmp_path):
    with pytest.raises(ValueError, match="iterations"):
        factory.build("x", tmp_path, tmp_path / "bad", "missing", iterations=4)


def test_interview_does_not_propagate_fabricated_assumptions():
    from forgeai.intake import interview

    class Noisy(Script):
        def ask(self, stage, data, schema):
            req = super().ask(stage, data, schema)
            req.assumptions = ["Policies are translated into eight languages"]
            req.questions = ["When do receipts expire?"]
            req.tone = "unspecified"
            return req

    req = interview(Noisy(), {}, False)
    assert req.questions == ["What tone should it use?"]
    assert req.assumptions == ["Default tone: clear and professional"]


def test_optional_experiments_keep_reference_immutable(tmp_path, monkeypatch):
    from forgeai import comparison, experiments
    from forgeai.io import digest

    class Variant(Script):
        def ask(self, stage, data, schema):
            if stage == "alternative":
                return schema(
                    system_prompt="Cite each verified source when answering booking questions.",
                    top_k=4,
                )
            return super().ask(stage, data, schema)

    docs = tmp_path / "docs"
    docs.mkdir()
    for n in range(2):
        (docs / f"{n}.md").write_text(
            " ".join(f"Lab booking rule {n} governs instrument {i}." for i in range(12))
        )
    monkeypatch.setattr(factory, "Provider", Variant)
    monkeypatch.setattr(experiments, "Provider", Variant)
    monkeypatch.setattr(comparison, "Provider", Variant)
    root = tmp_path / "reference"
    factory.build("booking", docs, root, "test", iterations=0)
    reference = root / "agent_final.json"
    frozen = digest(reference.read_bytes())
    result = experiments.tournament(reference, tmp_path / "tournament")
    assert len(result["counts"]) == 2 and result["winner"] == 1
    (docs / "1.md").write_text(
        " ".join(
            f"Lab qualification rule {n} requires instrument registration."
            for n in range(12)
        )
    )
    report = experiments.regression(reference, docs, tmp_path / "changes")
    assert report["changed_files"] == ["1.md"] and report["unresolved_or_obsolete"]
    assert digest(reference.read_bytes()) == frozen


def test_budget_stop_keeps_selected_agent_and_partial_report(tmp_path, monkeypatch):
    class Exhausted(Script):
        def ask(self, stage, data, schema):
            if stage == "answer":
                raise BudgetExceeded("test limit")
            return super().ask(stage, data, schema)

    docs = tmp_path / "docs"
    docs.mkdir()
    for n in range(2):
        (docs / f"{n}.md").write_text(
            " ".join(f"Lab booking rule {n} governs instrument {i}." for i in range(12))
        )
    monkeypatch.setattr(factory, "Provider", Exhausted)
    out = tmp_path / "run"
    factory.build("booking", docs, out, "fixture")
    load(out / "agent_final.json")
    assert read(out / "scorecard.json")["status"] == "incomplete"
    assert read(out / "run_manifest.json")["status"] == "budget_exhausted"
    assert (out / "quality_report.md").is_file()


def test_intake_preserves_explicit_audience(monkeypatch):
    from forgeai.intake import interview

    class MissingAudience(Script):
        def ask(self, stage, data, schema):
            req = super().ask(stage, data, schema)
            req.audience = "unspecified"
            return req

    for people, verb in [
        ("purchasing staff", "look up"),
        ("campus researchers", "book"),
    ]:
        req = interview(
            MissingAudience(), {"brief": f"Help {people} {verb} equipment."}
        )
        assert req.audience == people
        assert "Who will use this assistant?" not in req.questions


def test_small_unseen_corpus_produces_an_honest_package(tmp_path, monkeypatch):
    docs = tmp_path / "notes"
    docs.mkdir()
    (docs / "access.md").write_text(
        "# Collection\nLibrary passes expire after 14 days."
    )
    monkeypatch.setattr(factory, "Provider", Script)
    out = tmp_path / "result"
    factory.build("booking", docs, out, "test", iterations=0)
    assert read(out / "run_manifest.json")["status"] == "finished"
    assert not read(out / "eval_validation.json")["adequate_for_demo"]
    assert "limited evaluation set" in (out / "quality_report.md").read_text()
    assert load(out / "agent_final.json")[0].name
