# Unattended review

From the repository root with the virtual environment active and a Groq free-tier key configured in the ignored .env file:

```sh
unset FORGEAI_URL
forgeai doctor --model openai/gpt-oss-20b --encoder sentence-transformers/all-MiniLM-L6-v2
forgeai build --brief-file /path/to/brief.txt --docs /path/to/documents --unattended --out runs/unseen-01 --model openai/gpt-oss-20b --encoder sentence-transformers/all-MiniLM-L6-v2
python scripts/audit_run.py runs/unseen-01
forgeai chat --agent runs/unseen-01/agent_final.json
```

Use a fresh output directory. Omit the encoder for lexical-only operation. Provide selectable-text PDF, UTF-8 Markdown/text or CSV with unique headers. Image-only PDFs need OCR before submission. A corpus with insufficient distinct evidence may fail the evaluation coverage gate; inspect eval_validation.json. The initial agent and corpus snapshot remain loadable through the CLI if that gate fails.

For a live monitor, run `python scripts/inspect_progress.py runs/unseen-01` from a second terminal. To bound resources, build accepts --max-calls, --max-tokens, --max-seconds and --iterations (0–3). Wall-time limits prevent scheduling new calls; the HTTP timeout bounds an active request.

Inspect the source manifest, coverage decisions and restrictions. Select a development failure and follow its evidence identifiers into chunks.json. Compare the actual answer against source facts before accepting the judge's verdict. Ask one supported and one unsupported question in chat and inspect the saved demo examples for reference. A full real-model run can exceed a live interview slot.
