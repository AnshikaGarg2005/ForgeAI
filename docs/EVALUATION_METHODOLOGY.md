# Evaluation protocol for the hosted release

The generator creates questions before collecting candidate answers. It extracts section summaries and masked quantities from document spans, derives lookups and extended-price questions from CSV fields, and composes cross-document questions from facts in distinct sources. Sparse unstructured text uses model-proposed questions and a separate audit prompt.

For out-of-scope cases, the model proposes domain-specific actions beyond the read-only registry. A fallback derives prohibited write operations from actual file names. Ambiguous cases refer to competing source choices or a selection that the user did not identify. An earlier trial let the model decide which ordinary policy questions were ambiguous; its incorrect labels led to that trial being discarded.

Source IDs, expected quotes and tool requirements are validated. Near duplicates and whole-answer leaks are rejected. Numerical procurement cases carry a reference subtotal computed independently of the runtime. A pass requires the expected number in the answer and a matching calculator result, as well as correct behavior, applicable tools and a positive semantic verdict.

The split is frozen before baseline. Five cases are held out when there is sufficient evidence; small corpora reserve fewer. Too little evidence for 20 cases is reported explicitly. The strict demo audit checks the assignment minimum and required categories. Quality estimates on tiny or mechanically composed sets are limited.

The critic can inspect development failures only. It modifies a single field and rescans the entire development set. An improvement is accepted only with a strict gain and zero new failures. The selected definition is frozen before the final holdout run. The shared model and correlated source facts limit the reliability of both splits.

The current judge sees anonymized single responses. The hosted calibration files identify its strengths and failures. Six examples are a diagnostic, not an estimate of accuracy on future briefs.
