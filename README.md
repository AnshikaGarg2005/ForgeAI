# ForgeAI
**From Intent to Verified Intelligence.**

ForgeAI is licensed under the [MIT License](LICENSE).

A local Python factory compiles a brief and document folder into a portable agent. Its central review artifact is a chain from requirement to source chunk, generated question, answer, judgment and patch decision.

## Free hosted inference

The default provider is Groq with openai/gpt-oss-20b. Use a Free Plan organization. From this directory copy .env.example to .env and set GROQ_API_KEY there, or supply it through your environment. The key is read at runtime. The two hosted builds send the synthetic demo evidence to Groq and use a cached MiniLM encoder on the machine. The local LLM servers can remain off.

With the dense and dev extras installed and the encoder cached, run `PYTHONPATH=. python scripts/hosted_demos.py`. Each invocation creates a fresh timestamped directory under runs. Its comparison.json records score denominators, split-hash equality, cumulative request time and hosted elapsed time. The existing scorecards below were measured locally. See docs/HOSTED_PLAN.md for the assignment gap analysis.

## Reproduce the historical local workflow

To opt back into Ollama, set `export FORGEAI_URL=http://127.0.0.1:11434` before using the commands below.
Use Python 3.12 and a running local Ollama service.
```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
ollama pull qwen2.5:1.5b
python -m pytest -q
forgeai demo --name crew_welfare --out runs/crew
forgeai demo --name spare_parts --out runs/parts
forgeai build --unattended --brief-file brief.txt --docs ./documents --out runs/review
forgeai chat --agent runs/review/agent_final.json
forgeai evaluate --agent runs/review/agent_final.json
```
Choose a fresh output directory for every build. For llama.cpp set FORGEAI_URL to the local server URL ending in /v1 and pass its model alias via --model. Optional dense retrieval requires the dense extra and a locally installed encoder passed via --encoder. Without it the runtime uses BM25. Dependencies with large transitive graphs are not fully locked.

## Architecture
```mermaid
flowchart LR
  A[Brief and source files] --> B[Intake]
  B --> C[Capability evidence matrix]
  C --> D[Agent definition]
  A --> E[Evaluation generation and audit]
  E --> F[Frozen development split]
  D --> G[Runtime]
  F --> G
  G --> H[Judge and critic]
  H --> I[Field patch]
  I --> G
  H --> J[Select accepted version]
  J --> K[Held-out evaluation and report]
```

The portable package includes chunks and row data, source manifest, and the definition. The runner checks the chunk digest and consults only declared tools. PDF extraction preserves pages and CSV ingestion preserves records. Image-only PDFs need external OCR.

## Review guide
Start with forgeai/factory.py. Read the scope guard before the definition compiler, then follow a case through score(). Study forgeai/runtime.py for citation checks and forgeai/tools.py for registry enforcement. Demo documents are fictional and unsuitable for operational decisions. The fixture authoring inputs and text are preserved in scripts/fixtures.py.

One case passes only if required behavior, required tools, correctness, completeness and grounding all pass. Uncertain semantic judgments fail. Development and holdout use the same source collection. Question-level splitting can leave related facts on both sides. A zero-regression policy rolls back any patch that loses an earlier pass. The loop permits up to three attempts after baseline. The judge sees one unnamed response at a time and evaluates facts; the same model serving multiple roles can propagate correlated mistakes.

## Recorded results

| Domain | Baseline | Patch 1 | Selected | Held out |
|---|---:|---:|---:|---:|
| Crew welfare | 5/23 | 1/23 | 5/23 | 0/5 |
| Spare parts | 7/20 | 7/20 | 7/20 | 2/5 |

Both targeted patches rolled back. The standalone procurement package returned the correct series and stock for NS-120 and refused an unsupported certification. The crew package refused dental coverage but failed to provide a citation on a supported relocation question. The independent judge calibration agreed with three of six known labels. These measurements warrant human review before any operational use.

Start with [the acceptance audit](docs/REQUIREMENTS_TRACEABILITY.md), [the exact run environment](docs/REPRODUCIBILITY.md) and [the live-review runbook](docs/UNSEEN_BRIEF_RUNBOOK.md). The complete traces are in [crew welfare](artifacts/final_crew_welfare) and [spare parts](artifacts/final_spare_parts). Scripts and fixture source are included in this project folder. No paid service is required.

## Reviewer dashboard and experiments

```sh
.venv/bin/python -m pip install -e '.[ui,dense,dev]'
.venv/bin/python -m streamlit run app/dashboard.py --server.address 127.0.0.1
unset FORGEAI_URL
.venv/bin/forgeai doctor --model openai/gpt-oss-20b --encoder sentence-transformers/all-MiniLM-L6-v2
.venv/bin/forgeai tournament --agent runs/crew/agent_final.json --out runs/crew-tournament
.venv/bin/forgeai regression --agent runs/crew/agent_final.json --docs updated-documents --out runs/crew-regression
.venv/bin/forgeai compare --reference runs/crew/agent_final.json --candidate human-package/agent_final.json --out runs/comparison
```

Use the same model and knowledge base for a human comparison. A genuinely human-written baseline and public hosting remain pending. The dashboard can launch unattended builds against the configured hosted service or inspect recorded demo runs without inference. Its **Overview** page contains setup, build, review, chat and download guidance. See [the quick start](docs/QUICKSTART.md) for terminal setup and troubleshooting.

A third real-model run on university lab reservations scored 17/22 development and 4/5 held out, with optimization disabled for this generalization check. The full [engineering handover](docs/HANDOVER.md) identifies which claims were verified and which optional work is pending.

## Verified hosted benchmark

Both Groq demonstrations finished and passed the artifact audit. Crew welfare achieved 23/23 development and 4/5 held out. Procurement achieved 18/20 development and 5/5 held out. See [the measured local/hosted comparison](artifacts/hosted_groq/comparison.md) and both hosted run folders for the underlying evidence. The earlier local scorecards remain under their original paths.

## Current source verification

The completed hosted artifacts below are historical runs and predate the latest source edits. Recent attempts against current source did not complete: one stopped during baseline evaluation after Groq rate limits, and another received HTTP 401 during intake before later rate-limit pauses. Neither should be presented as a complete current-source hosted demonstration. See [the PDF acceptance audit](docs/REQUIREMENTS_TRACEABILITY.md) and [the post-hosting audit plan](docs/HOSTED_PLAN.md).

## Current end-to-end status

The [PDF acceptance audit](docs/REQUIREMENTS_TRACEABILITY.md) distinguishes implementation from tested behavior. Recent `runs/` records are local development attempts and are excluded from Git. The latest attempts were incomplete because Groq rejected a credential and enforced free-tier limits. No fresh full end-to-end hosted run has verified the latest source.

The dashboard and CLI cap build attempts at 120 by default, batch evidence checks, save validated checkpoints, and resume eligible incomplete runs. Set optimization iterations to `0` to reduce requests. Provider free-tier limits and response time can still interrupt or slow a run; the cap limits ForgeAI's attempts but cannot guarantee provider availability. Playground questions have their own small request cap. See [the resume instructions](docs/QUICKSTART.md#6-build-an-agent-from-your-own-documents).

## Quick start

For setup, Groq key configuration, a recorded-run audit, a new build, chat and the dashboard, see [docs/QUICKSTART.md](docs/QUICKSTART.md).
