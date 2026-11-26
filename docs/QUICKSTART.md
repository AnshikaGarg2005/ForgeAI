# ForgeAI quick start

These instructions use Groq hosted inference. They do not start a local language model. Python 3.12 is recommended.

## 1. Open the project

Download and unzip ForgeAI-Hosted-Reviewed.zip. Open Terminal in the extracted ForgeAI folder, where README.md and pyproject.toml are located.

## 2. Create the environment and install

macOS or Linux:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dense,ui,dev]'
```

The embedding model runs on your computer. Language-model requests go to Groq.

## 3. Configure your Groq key

Copy the example key file:

```sh
cp .env.example .env
```

Open `.env` in a text editor and set `GROQ_API_KEY=your_actual_key`. Keep this file private. ForgeAI reads the key from `.env` or the `GROQ_API_KEY` environment variable. The submission ZIP does not contain the key.

## 4. Check the setup

```sh
unset FORGEAI_URL
forgeai doctor --model openai/gpt-oss-20b --encoder sentence-transformers/all-MiniLM-L6-v2
```

A successful check lists the hosted model and reports an empty `errors` list. If Groq returns a rate limit, wait for the account limit to reset before running a build.

## 5. Audit the recorded demonstrations

The completed runs are included. This command checks their saved artifacts without making model calls:

```sh
python scripts/audit_run.py artifacts/hosted_groq/crew_welfare artifacts/hosted_groq/spare_parts
```

## 6. Build an agent from your own documents

Create `brief.txt` with one paragraph. Put searchable PDF, CSV, TXT or Markdown files in `documents/`.

```sh
forgeai build \
  --brief-file brief.txt \
  --docs ./documents \
  --out runs/my-first-agent \
  --model openai/gpt-oss-20b \
  --encoder sentence-transformers/all-MiniLM-L6-v2 \
  --unattended
```

A successful run writes `runs/my-first-agent/agent_final.json` and `quality_report.md`. Review the unsupported topics, evaluation results and remaining failures.

The CLI defaults to a total cap of 120 model attempts, including retries. You can lower it with `--max-calls`; reaching the cap writes an incomplete scorecard and preserves completed cases. Free provider limits are shared and can still stop a run before this cap. If the quota resets later, resume the same run with the same brief, documents, model and encoder:

```sh
forgeai build --brief-file brief.txt --docs ./documents --out runs/my-first-agent \
  --model openai/gpt-oss-20b --encoder sentence-transformers/all-MiniLM-L6-v2 \
  --max-calls 120 --iterations 0 --resume --unattended
```

The dashboard provides the same resume action on **Pipeline** for an incomplete run. Completed evaluation cases and generated artifacts are reused when their saved fingerprints still match. To reduce requests, keep optimization at `0`; each extra iteration can add model calls. Resume increases the total call cap and does not reset provider-side quota.

## 7. Chat with the generated agent

```sh
forgeai chat --agent runs/my-first-agent/agent_final.json
```

Enter `/quit` to exit.

## 8. Open the dashboard

From the ForgeAI project folder, run:

```sh
.venv/bin/python -m streamlit run app/dashboard.py --server.address 127.0.0.1
```

Using the virtual environment's Python explicitly avoids the common `ModuleNotFoundError: No module named 'forgeai'` caused by starting Streamlit with a different Python installation. The dashboard also adds the project root to its import path, but its dependencies still need to be installed in `.venv`.

Open the local address printed by Streamlit. Keep that terminal open while using the dashboard. The **Overview** page in the app repeats setup and operating guidance. Use **New build** to create a run, **Build monitor** to inspect progress, and **Quality report** to review and download the completed evidence bundle. Press Ctrl+C in the terminal to stop the dashboard.
