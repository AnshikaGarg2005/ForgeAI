# Five-minute review

- **0:00–0:45** Show the brief and source folder. Explain that each new brief goes through the same compiler.
- **0:45–1:30** Trace one capability from the requirements to a source chunk. Inspect the actual restriction where evidence is missing.
- **1:30–2:15** Open the blueprint and explain each tool permission. CSV searches operate on the snapshot; model output cannot add a tool.
- **2:15–3:15** Pick a generated case. Locate its verbatim expected span, response and judgment. Explain that a real quote can still make a poor test if it does not entail the answer.
- **3:15–4:15** Show a real ledger entry only when one exists. A higher overall score loses if any earlier passing case regresses. The holdout is read for final evaluation only.
- **4:15–5:00** Run a fresh question in chat. Report the two evaluation denominators and a remaining failure. If a build failed, present its trace as a failure analysis.

## Questions worth practicing

**How is a retrieval miss distinguished?** An expected source absent from the retrieved set is a retrieval-miss signal. It is a heuristic: another passage could contain equivalent evidence.

**Why combine ranking methods?** Lexical ranking handles exact part IDs. An optional local encoder helps with paraphrases. Reciprocal rank fusion combines rank positions without calibrating raw scores.

**Why a small open model?** It permits offline execution and exposes orchestration failures that a larger service might hide. JSON validation retries once. A valid structure still needs evidence checks.

**What prevents memorization?** The critic sees development failures. Patches change a bounded parameter or a general instruction. The holdout split is question-level, so correlated sources limit independence.

**How would you scale?** Cache embeddings by content hash, add concurrent inference behind an explicit scheduler, and evaluate on independently labeled briefs. Measure retrieval and judge reliability before broadening autonomy.
