# Reading a verdict

The judge returns separate booleans for factual correctness, completeness and grounding, an uncertainty flag and a rationale. The evaluator checks expected behavior and required tool calls independently. It scores one response at a time without candidate name or iteration number, so pair position has no role. Word count earns no points.

A shared model can repeat errors from case generation. Semantic agreement is not ground truth. Audit exact quotes and independent human labels when interpreting pass rates. The current runner does not repeat uncertain decisions or estimate inter-rater agreement. Runtime and provider errors count as failures and the raw error remains available.


## Observed calibration

The independent six-item manual calibration matched three expected labels. The judge accepted the wrong number and the unsupported late-fee claim. It rejected an appropriate refusal. It correctly handled the concise answer, verbose equivalent and inappropriate refusal. See artifacts/judge_calibration.json for the full inputs and verdicts. Treat both demo scorecards as outputs of this fallible evaluator. Cite exact passages and inspect examples when presenting the results.

## Hosted release

The original hosted diagnostic agreed with four of six manual labels. The release prompt explicitly asks the judge to inspect each additional claim and to distinguish missing information from a zero value. On the same calibration items it agreed with five of six labels. The appropriate late-fee refusal was still misgraded. These reused cases informed prompt development, so this result is a calibration diagnostic, not independent validation. See artifacts/hosted_judge_calibration.json and artifacts/release_judge_calibration.json.
