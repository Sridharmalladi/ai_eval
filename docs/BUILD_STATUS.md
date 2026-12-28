# Build status

## Phase 0 — baseline

- Inspected the existing FastAPI, React, SQLite, OpenRouter and CLI implementation.
- Baseline: `make test` — 36 passed; `make lint` — Ruff, TypeScript and Vite build passed.
- Existing untracked `rec.jpg` was preserved and not included in implementation changes.

## Phase 1 — in progress

- Added the installable `ai_eval` core API with typed cases/results, deterministic metrics, explicit pass/fail/error/skipped states, sync/async evaluation and batch evaluation.
- Added unit coverage for the new engine.
- Remaining: JSONL datasets, packaging smoke test in a clean environment, and integration into API/CLI.

## Design

The core engine is dependency-light and lives under `backend/ai_eval/core` and `metrics`. Metrics return typed evidence; the runner owns status aggregation and converts metric exceptions to `error`. The legacy evaluator remains as a compatibility layer while API, CLI, web and macOS clients migrate to the shared result schema.
