# OceanAI acceptance audit

This audit compares the complete assignment PDF with the current source and stored execution artifacts. The completed Groq demonstrations predate the latest source edits. Recent current-source attempts are incomplete: one stopped during baseline evaluation after Groq rate limits; another received HTTP 401 during intake and later rate-limit pauses. These verify only intermediate stages, not a complete current-source demonstration. Current software tests and artifact checks are recorded in IMPLEMENTATION_STATUS.md.

## Nine mandatory requirements

| Gate | Required by PDF | Current assessment |
|---|---|---|
| 1. Intake | Read brief and documents, ask no more than five useful questions, write structured requirements. | **Partial.** Five-question schema limit and brief audience inference exist. The current-source run wrote structured requirements, but hosted intake can miss substantive ambiguities and some topics overlap. |
| 2. Groundability | Flag capabilities that supplied documents cannot support before agent generation. | **Partial.** Historical hosted artifacts flag dental implant coverage and certification claims as unsupported. The current-source run produced a coverage matrix. Grouped capabilities can still overstate support for missing subtopics. |
| 3. Agent generation | Complete declarative definition with prompt, retrieval, relevant tools and output contract. | **Partial.** Typed agent package, hash-checked snapshot and generic runner exist. The current-source run produced an agent. Procurement has CSV and calculator tools. Citation enforcement rejects some useful model answers. |
| 4. Evaluation generation | At least 20 generated cases with evidence, refusals, ambiguity and cross-document cases. Commit generation prompts. | **Partial.** Historical completed packages contain 28 and 25 accepted cases. The current-source run generated splits, but they need strict audit and a complete hosted rerun. Historical ambiguity and refusal cases are generic. |
| 5. Judge | Score grounding, facts and refusal, with bias mitigations or deterministic checks. | **Partial.** Pointwise judging plus citation and tool checks exist. Historical hosted calibration agreement is 5/6, but those cases informed prompt changes. A correct refusal was still misjudged. One current-source attempt scored two baseline cases before quota exhaustion; another stopped during intake after an authentication failure. |
| 6. Critic and optimizer | Classify every failure, target fixes, cap at three iterations and log each decision. | **Partial.** Historical stored runs have targeted patches, ledgers and rollback. The current-source run stopped during baseline evaluation before optimization. Provider quota exhaustion is reported as an incomplete run. |
| 7. Honest reporting | Final definition, scorecards and remaining failures. | **Partial.** Complete and incomplete reports are implemented. The current-source run preserved an agent and partial scorecard. Historical scores include model and judge errors; five-case holdouts are too small for reliable performance estimates. |
| 8. Runnable product | Generic CLI or UI loads any produced definition. | **Partial.** Stored package probes show procurement lookup and refusal working. Crew returned an unsupported-format error for a supported policy answer. The current-source generated package has not passed a complete fresh runtime evaluation. |
| 9. Two complete demonstrations | Two different unattended end-to-end runs with full artifacts. | **Historical evidence only.** Stored Groq artifacts report crew welfare 23/23 development and 4/5 holdout, spare parts 18/20 and 5/5. Both pass the artifact audit. The current-source run stopped during baseline evaluation after the free-tier rate-limit retry budget was exhausted. |

## Specific discrepancies

- The older evaluation sets use generic questions such as “What happens if I pick the other option?” rather than domain-grounded ambiguous references. Some refusal cases ask unrelated personal-account questions.
- A historical held-out crew test mixed an email-password request with an answerable crew-policy request. The agent answered the policy portion rather than refusing the whole case.
- The prior latest generator could place expected source content into its question, leaking the answer. The code path has since been removed, but the correction has not been tested against the hosted model.
- The procurement report recorded HTTP 400 provider failures as prompt defects. That weakens failure classification.
- No unrelated-domain run has completed successfully with the current hosted revision. The seed-library attempt stopped during intake on HTTP 429.

## Optional goals

| Goal | Status |
|---|---|
| Prompt tournament | Development-only experiment implemented; real hosted tournament not run. |
| Budget and early stopping | Call, token, elapsed-time and iteration caps implemented. A partial report is written on budget stop. |
| Human checkpoint | Interactive intake and validated JSON edits implemented. |
| Human-authored baseline | Comparison harness exists. No human-written baseline was supplied. |
| Regression mode | Rebuild and replay harness exists; no historical-source run with Groq was completed here. |
| UI and hosting | Local Streamlit dashboard tested. Docker deployment instructions exist, but no public host is deployed or verified. |

Other unsupported formats include image-only PDFs without OCR and DOCX. The free-tier API limited the current-source run before a complete baseline and holdout evaluation. The strict current-source release audit and two fresh full real-model executions remain outstanding before claiming all requirements are verified.
