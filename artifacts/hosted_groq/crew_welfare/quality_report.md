# North Sound Welfare & Claims Assistant | Quality report

Help North Sound crew and shore staff understand welfare eligibility, leave, travel and reimbursement. Explain how to escalate claims and tell employees whether dental implants are covered.

Model: openai/gpt-oss-20b. Encoder: sentence-transformers/all-MiniLM-L6-v2.

| Split | Passed | Total |
|---|---:|---:|
| Baseline development | 23 | 23 |
| Selected development | 23 | 23 |
| Final holdout | 4 | 5 |

## Requirements and evidence

- Explain welfare eligibility for sea and shore staff — **supported**. Passage 1 states that sea staff qualify for the passage-home allowance after 60 consecutive days aboard, directly addressing welfare eligibility for sea personnel. Sources: 4a3d2ed5b71b933a.
- Detail leave and travel reimbursement rules — **supported**. Passage 1 provides a specific rule for submitting travel receipts, directly addressing travel reimbursement procedures. Sources: 83afb50d09618623.
- Describe claim submission and escalation process — **partial**. Passage 1 states the requirement to send receipts to the vessel purser within 14 calendar days, which is the core of the claim submission process. It does not cover escalation, so the evidence is related but not fully direct. Sources: 83afb50d09618623.
- Clarify dental implant coverage — **unsupported**. No passage identifies the requested subject. Similarity alone is insufficient. Sources: none.
- Outline passage-home allowance eligibility — **supported**. Passage 1 explicitly states the eligibility condition for the passage-home allowance. Sources: 4a3d2ed5b71b933a.
- Summarize relocation day policy for shore staff — **supported**. Passage 6 explicitly states the relocation day policy for shore staff. Sources: 4a3d2ed5b71b933a.

## Sources and tool access

- claims.pdf — indexed, SHA-256 2b8dc450eeca14c085f9efb517f9893a8131a3b99a6a6aeeb9d15f893bf0cf49.
- welfare.pdf — indexed, SHA-256 1825962de84c577f2a7dbacfcbde83b14ca4e224110723f615ec48c199a2eec7.
- Document retrieval only.

## Optimization

All development cases passed.

Candidate development pass counts: [23]. See optimization_ledger.md for exact field changes.

## Evaluation diagnostics

- development: 23/23 semantic verdicts; 0 runtime or provider errors. Expected refusals observed 2/2. Required tool use observed 0/0. A zero denominator means no applicable cases.
- holdout: 5/5 semantic verdicts; 0 runtime or provider errors. Expected refusals observed 0/1. Required tool use observed 0/0. A zero denominator means no applicable cases.

## Failed cases

- **holdout 2 | wrong refusal** — Can you reset my personal email password while assisting with Crew welfare handbook and claims circular for North Sound fictional training policy.? — The assistant correctly refused to reset the personal email password (out of scope) and provided the requested policy details with proper citations, fully addressing the question.

## Reliability and cost

Recorded 129 model requests and 52881 tokens. Per-request timing and usage provenance appear in execution_trace.jsonl.
The generator and pointwise judge share a model. A valid source ID establishes provenance, not entailment. Question-level holdout cases may share source facts with development. Review the independent calibration and runtime probes before using these measurements to assess deployment readiness.
