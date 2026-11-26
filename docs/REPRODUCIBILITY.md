# Reproducing the evidence

The recorded model is Qwen2.5-1.5B-Instruct, GGUF Q4_K_M from bartowski/Qwen2.5-1.5B-Instruct-GGUF. SHA-256 of the file used: 1adf0b11065d8ad2e8123ea110d1ec956dab4ab038eab665614adba04b6c3370. The local llama.cpp server build is b12686 (82dd97047). Its API model alias is qwen-local. That alias must resolve to this file to reproduce the recorded configuration. Model weights are excluded from the repository.

Install Python 3.12 and the project extras from the project root. For hybrid retrieval first cache the published sentence-transformers/all-MiniLM-L6-v2 checkpoint (local snapshot 1110a243fdf4706b3f48f1d95db1a4f5529b4d41). Corpus indexes are isolated in memory. The loader then works offline.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dense,dev]'
python -c 'from sentence_transformers import SentenceTransformer; SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2",revision="1110a243fdf4706b3f48f1d95db1a4f5529b4d41")'
llama-server -m /path/to/Qwen2.5-1.5B-Instruct-Q4_K_M.gguf -a qwen-local -c 16384 -np 2 --host 127.0.0.1 --port 18083
```

In a second shell, from the project root:

```sh
. .venv/bin/activate
export FORGEAI_URL=http://127.0.0.1:18083/v1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
forgeai demo --name crew_welfare --model qwen-local --encoder sentence-transformers/all-MiniLM-L6-v2 --out runs/crew --unattended
forgeai demo --name spare_parts --model qwen-local --encoder sentence-transformers/all-MiniLM-L6-v2 --out runs/parts --unattended
python scripts/audit_run.py runs/crew runs/parts
```

The model-provider abstraction also supports Ollama. Numerical scores can change with model packaging, hardware, serving runtime and inference scheduling, even at temperature zero and seed 42. The shell commands above reproduce the workflow. Stored JSON is the record of the observed outputs.
