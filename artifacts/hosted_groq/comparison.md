# Hosted and local ForgeAI runs

The hosted agent and semantic judge used Groq gpt-oss-20b. The historical local agent and judge used Qwen2.5-1.5B-Instruct. Both used the same synthetic source corpora and cached MiniLM encoder.

| Domain | Provider | Development | Holdout | Model-stage trace entries | Sum of request seconds | Whole-run seconds |
|---|---|---:|---:|---:|---:|---:|
| crew_welfare | local | 5/23 | 0/5 | 84 | 779.6 | unrecorded |
| crew_welfare | groq | 23/23 | 4/5 | 64 | 284.3 | 289.8 |
| spare_parts | local | 7/20 | 2/5 | 82 | 731.5 | unrecorded |
| spare_parts | groq | 18/20 | 5/5 | 93 | 593.1 | 594.8 |

## Comparability

- crew_welfare, development: 23/23 local case records also appear verbatim among the 23 hosted cases.
- crew_welfare, holdout: 4/5 local case records also appear verbatim among the 5 hosted cases.
- crew_welfare: cumulative model request time decreased by 63.5%.
- spare_parts, development: 19/20 local case records also appear verbatim among the 20 hosted cases.
- spare_parts, holdout: 5/5 local case records also appear verbatim among the 5 hosted cases.
- spare_parts: cumulative model request time decreased by 18.9%.

The request timers include free-tier throttling and retries. End-to-end local runtime was not recorded. Different numbers of optimizer iterations affect total runtime. Score differences include changes in both the answering model and the judge. Each holdout contains only five cases.
