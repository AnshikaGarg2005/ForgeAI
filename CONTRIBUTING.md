# Contributing

## Development setup

Use Python 3.12 and install the development dependencies:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,ui]'
```

Configure a provider key locally in `.env` when you need live inference. Never commit `.env`, provider keys, run outputs, or private source documents. The repository includes `.env.example` with an empty value.

## Before opening a pull request

Run the same checks used by CI:

```sh
.venv/bin/python -m pytest -q
.venv/bin/ruff check app forgeai scripts tests
.venv/bin/ruff format --check app forgeai scripts tests
```

Do not make live hosted model calls in tests. Add deterministic tests with mocked providers for changes to model orchestration, retry handling, checkpoints, or artifact validation. Describe any remaining provider-dependent verification in the pull request.

## Data and evaluation changes

Demo documents are fictional. Preserve source provenance in generated cases and do not report historical scorecards as results from the current source revision. Avoid committing user documents, credentials, local model weights, or generated run folders.
