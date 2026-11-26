# Execution boundaries

The CLI owns paths and run settings. Ingestion creates immutable source and chunk snapshots. Intake and coverage read a retrieval index over this snapshot. The generator combines their decisions into a typed definition, then the runtime independently checks the tool allowlist. Evaluation generation uses source windows rather than candidate answers. Only validated cases enter the two frozen files.

Each candidate evaluation goes through the same runtime as interactive chat. Score records contain answer, retrieved passages, actual tool execution, judgment and failure classification. The optimizer modifies one field at a time. The final definition is selected before the factory scores the holdout.

See factory.py for stage order, provider.py for budgets and model transport, and runtime.py for the independently loadable package interface.
