from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


Tool = Literal["csv_lookup", "calculator", "current_date", "weather"]
State = Literal["supported", "partial", "unsupported", "uncertain"]


class Chunk(Record):
    id: str
    source: str
    location: str
    text: str
    row: dict[str, str] | None = None


class Intake(Record):
    name: str = Field(min_length=1)
    objective: str
    scope: str
    audience: str
    tone: str
    must_answer: list[str] = Field(min_length=1, max_length=15)
    must_refuse: list[str]
    questions: list[str] = Field(max_length=5)
    assumptions: list[str]
    output_expectations: str


class Coverage(Record):
    status: State
    evidence: list[str]
    explanation: str
    restriction: str
    tool: Tool | None = None


class PromptDraft(Record):
    system_prompt: str = Field(min_length=16)
    top_k: int = Field(ge=1, le=8)


class Blueprint(Record):
    system_prompt: str = Field(min_length=16)
    top_k: int = Field(ge=1, le=8)
    tools: dict[Tool, str]


class Agent(Blueprint):
    version: Literal["1"] = "1"
    name: str
    requirements: Intake
    coverage: dict[str, Coverage]
    kb: Literal["chunks.json"] = "chunks.json"
    kb_sha256: str
    manifest: Literal["document_manifest.json"] = "document_manifest.json"
    encoder: str | None
    model: str
    chunk_size: int
    overlap: int
    output_contract: Literal["Answer.v1"] = "Answer.v1"


class Answer(Record):
    status: Literal["answer", "refuse", "clarify"]
    text: str = Field(min_length=1)
    citations: list[str]


class ToolCall(Record):
    name: Tool
    arguments: dict


class Decision(Record):
    call: ToolCall | None = None
    answer: Answer | None = None

    @model_validator(mode="after")
    def exclusive(self):
        if (self.call is None) == (self.answer is None):
            raise ValueError("Provide exactly one answer or call")
        return self


class Fact(Record):
    source_id: str
    quote: str = Field(min_length=2)


class Case(Record):
    category: Literal[
        "direct",
        "paraphrase",
        "cross_document",
        "ambiguous",
        "out_of_scope",
        "unsupported",
        "tool",
        "numerical",
        "conflict",
        "injection",
    ]
    question: str = Field(min_length=8)
    behavior: Literal["answer", "refuse", "clarify"]
    facts: list[Fact]
    expected_tools: list[Tool] = []
    expected_number: float | None = None
    difficulty: Literal["easy", "moderate", "hard"]


class Batch(Record):
    cases: list[Case]


class Verdict(Record):
    grounded: bool
    correct: bool
    complete: bool
    uncertain: bool
    reason: str


class Audit(Record):
    valid: bool
    reason: str
