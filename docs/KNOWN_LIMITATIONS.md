# Known limits

- The lexical-only default misses synonyms. Dense retrieval is opt-in, requires locally cached weights, and recomputes embeddings when loading a package.
- A matching evidence ID cannot prove entailment. Both capability assessment and case auditing use a fallible model.
- The corpus loader reports unreadable and duplicate files. It has no OCR or DOCX extraction and does not split wide CSV records.
- Questions can share facts across splits. A pointwise shared-model judge cannot establish human-level reliability.
- Generated tool dependencies and restrictions require review. The runtime enforces authorization, but a model may decline to call an available tool or misinterpret its result.
- Candidate evaluation records per-case provider errors as failures. The first matching taxonomy label is a diagnostic hypothesis.
- Partial files survive interruption. Build runs can resume from verified checkpoints when the original brief, sources, model, prompts and saved evaluations still match. Provider quota and availability still apply. Regression mode performs a separate full rebuild and replays resolvable historical cases.
- A grounding check uses a shared vocabulary test alongside model-selected evidence. Synonyms with no shared content words can cause false refusals. Grouped capabilities can hide a missing subrequirement.
- Five authored ambiguity and safety probes are included in each suite. Masked-number and combined-section questions are mechanical and sometimes unnatural. Distinct questions can share the same source fact across splits.
- The six-item calibration exposes false passes and false failures. Published rates describe the implemented judge. A separate human evaluation would be needed for deployment decisions.

For the current release, source-specific permission and ambiguous-reference cases replace the historical five generic probes described above. Composed questions and small held-out samples remain limitations. The original local runs and the first hosted benchmark are retained as historical evidence, with their original methodologies.
