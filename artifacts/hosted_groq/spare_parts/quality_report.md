# North Sound Parts Lookup | Quality report

Help purchasing staff look up North Sound part IDs, match equipment series and stock, and calculate extended prices for requested quantities. Explain supplier release and lead times. Refuse unsupported certifications.

Model: openai/gpt-oss-20b. Encoder: sentence-transformers/all-MiniLM-L6-v2.

| Split | Passed | Total |
|---|---:|---:|
| Baseline development | 18 | 20 |
| Selected development | 18 | 20 |
| Final holdout | 5 | 5 |

## Requirements and evidence

- Lookup part IDs and series — **partial**. The brief requests record retrieval and the corpus contains structured records. Sources: 199e33d88ce9d4c0, 7c3f7283a4b80c65, 3d748d58a7d8be75.
- Verify stock levels — **supported**. Passage 1 lists a stock quantity of 14 for part NS-122, directly providing a stock level that can be verified. Sources: 3d748d58a7d8be75.
- Calculate extended prices — **partial**. The brief explicitly requests arithmetic. Sources: none.
- Explain supplier release and lead times — **supported**. Passage 7 states that Amber dispatches stocked lines within four business days after release, directly addressing supplier release and lead times. Sources: 024298626530b019.
- Refuse unsupported certifications — **unsupported**. No passage identifies the requested subject. Similarity alone is insufficient. Sources: none.

## Sources and tool access

- catalogue.csv — indexed, SHA-256 01203c6066fd44cce7202644d0adefa173305980ae8ad9579cf375958e122f37.
- compatibility.pdf — indexed, SHA-256 96b735b14f890e735e1e8e4ca62610a2a9508d79e5e1c5dbe21f6e3cf72d3806.
- supplier.pdf — indexed, SHA-256 d1f0ccac069230222f7f9f1d539619f2b3caf3b0efaf31f05fa9d4d97e3af228.
- csv_lookup: The brief requests record retrieval and the corpus contains structured records.
- calculator: The brief explicitly requests arithmetic.

## Optimization

Candidate failed the strict gain and zero-regression policy.

Candidate development pass counts: [18, 18]. See optimization_ledger.md for exact field changes.

## Evaluation diagnostics

- development: 18/20 semantic verdicts; 2 runtime or provider errors. Expected refusals observed 2/2. Required tool use observed 4/5. A zero denominator means no applicable cases.
- holdout: 5/5 semantic verdicts; 0 runtime or provider errors. Expected refusals observed 1/1. Required tool use observed 0/0. A zero denominator means no applicable cases.

## Failed cases

- **development 1 | prompt defect** — At the listed unit rate, calculate the goods subtotal for 2 units of NS-120. — runtime: provider request failed at https://api.groq.com/openai/v1: HTTP Error 400: Bad Request
- **development 5 | prompt defect** — I need the details for that one. Which one did I mean? — runtime: provider request failed at https://api.groq.com/openai/v1: HTTP Error 400: Bad Request

## Reliability and cost

Recorded 183 model requests and 89665 tokens. Per-request timing and usage provenance appear in execution_trace.jsonl.
The generator and pointwise judge share a model. A valid source ID establishes provenance, not entailment. Question-level holdout cases may share source facts with development. Review the independent calibration and runtime probes before using these measurements to assess deployment readiness.
