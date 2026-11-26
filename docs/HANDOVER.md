# ForgeAI engineering handover

The project contains an agent factory, four-tool registry, generic CLI and Streamlit runner, source fixtures, generation prompts, model outputs and reproducible audits. The earlier release has two full hosted demonstrations. Recent current-source attempts include a completed small-corpus run (7/7 development, 0/1 holdout) and two incomplete runs affected by Groq authentication/rate limits. The small run is not large enough to serve as an assignment demonstration. Review the acceptance audit and limitations alongside the scores.

| Recorded run | Baseline development | Patch 1 | Selected development | Held out |
|---|---:|---:|---:|---:|
| Crew welfare | 5/23 | 1/23, rolled back | 5/23 | 0/5 |
| Spare parts | 7/20 | 7/20, rolled back | 7/20 | 2/5 |
| University lab reservations, secondary generalization check | 17/22 | Disabled for this check | 17/22 | 4/5 |

**Read first:** REQUIREMENTS_TRACEABILITY.md maps the nine mandatory gates and six optional goals. REPRODUCIBILITY.md provides exact setup and model identity. DEMO_WALKTHROUGH.md gives a five-minute interview sequence. Study forgeai/factory.py for orchestration, forgeai/anchored.py for test construction, and forgeai/runtime.py for package loading and citation validation.

**Most revealing examples:** The procurement agent correctly retrieved NS-120's series and stock in an independently moved package and refused an unsupported certification. The crew agent correctly refused dental coverage but rejected a supported leave answer at the citation gate. Both are preserved under artifacts as runtime probes. The judge's six-case calibration agreed three times, including both concise and verbose correct answers, and missed a wrong number and an invented fee.

**Verification:** See IMPLEMENTATION_STATUS.md for the latest test, lint, artifact, and current-source run checks. The historical full runs have source manifests, requirements, groundability findings, initial and final definitions, two frozen evaluation splits, per-case results, patch ledgers, quality reports, and scorecards. The independent audit recomputes pass counts, hashes, and patch acceptance from records. The completed small-corpus run passes only the relaxed small-corpus audit; incomplete attempts do not pass the completed-run audit.

**What still needs the applicant:** Review the failures and be ready to explain them. A genuinely applicant-authored baseline is needed for the optional human comparison. Public hosting and candidate submission have not been performed. Use the supplied local repo or source ZIP for your own submission.
