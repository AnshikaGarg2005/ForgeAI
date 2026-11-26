# Review with hosted inference

Use the hosted submission folder named in the top-level README. Its real agents expect Groq model openai/gpt-oss-20b. The artifact archive contains no credentials. Install Python 3.12 and configure a free-tier Groq key as described in the README.

## Run a new brief
```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -e '.[dense,ui,dev]'
python -c 'from sentence_transformers import SentenceTransformer; SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2",revision="1110a243fdf4706b3f48f1d95db1a4f5529b4d41")'
unset FORGEAI_URL
forgeai doctor --encoder sentence-transformers/all-MiniLM-L6-v2
forgeai build --brief-file brief.txt --docs ./documents --unattended --encoder sentence-transformers/all-MiniLM-L6-v2 --out runs/review-01
forgeai chat --agent runs/review-01/agent_final.json
```

For a small corpus, inspect eval_validation.json and the quality report. The generator may return fewer than 20 meaningful cases; the report flags limited coverage. The assignment's two required demonstration packages must each clear the separate strict audit. On a model-budget stop, open the partial scorecard and stopping reason. When a definition exists, the factory preserves the last selected version.

## Dashboard
```sh
.venv/bin/python -m streamlit run app/dashboard.py --server.address 127.0.0.1
```

Choose a recorded hosted run to inspect evidence and scores. The Playground sends the question and relevant source excerpts to Groq. The dashboard and cached encoder run locally; no local LLM server is required.

## Optional deployment
The repository includes a Dockerfile that starts the dashboard on port 7860 and preloads the encoder during image build. Supply GROQ_API_KEY through the hosting service's secret store at runtime. The container permits writes under /app/runs. Keep access private while using a personal API key; every authorized dashboard user can start builds against the same account. No public site was published or verified as part of the submission.
