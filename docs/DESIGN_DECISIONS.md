# Architecture decisions

1. **Ship a typed definition and immutable evidence snapshot.** Local JSON avoids executing model-generated Python. Chunk IDs resolve to a source location and content hash, so the runtime can move with its package.
2. **Combine rank positions.** BM25 is useful for exact symbols and MiniLM for paraphrases. Reciprocal rank fusion avoids assuming the two scores have comparable units. It can still rank a related but insufficient passage highly.
3. **Constrain intake.** The model interprets the brief. The host asks only about missing requester preferences, clears unverified model-authored assumptions and explicitly records the defaults it applies.
4. **Tie tools to concrete capabilities.** An explicit record lookup plus CSV data enables lookup. Requested arithmetic enables the calculator. The runtime checks permissions independently. Row lookup uses the snapshot and preserves column names.
5. **Anchor expected answers before execution.** Source sections, masked quantities and structured records supply reproducible expected evidence. The five reusable safety and ambiguity probes are authored supplements. Cross-document composition can make questions less natural.
6. **Reject a patch if any prior pass regresses or the pass count fails to improve.** On small suites the rule is simple to audit. Judge variance can lead to rejection of a useful patch.
7. **Measure the judge separately.** Six fixed cases with known labels reveal failure modes that score distributions alone conceal. The calibration set is small and cannot supply an error correction for the reported scores.
