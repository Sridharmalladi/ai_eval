# Build status

## Phase 0 — baseline

- Inspected the existing FastAPI, React, SQLite, OpenRouter and CLI implementation.
- Baseline: `make test` — 36 passed; `make lint` — Ruff, TypeScript and Vite build passed.
- Existing untracked `rec.jpg` was preserved and not included in implementation changes.

## Phase 1 — complete

- Added the installable `ai_eval` core API with typed cases/results, deterministic metrics, explicit pass/fail/error/skipped states, sync/async evaluation and batch evaluation.
- Added unit coverage for the new engine.
- Added and tested the installable SDK surface.

## Phase 2/3 — partial

- Added versioned content-hashed JSONL datasets.
- Added framework-neutral agent trace schemas and checks for allowed tools, required actions, and false success claims after tool failures.
- Added release policies with PASS, BLOCK and INSUFFICIENT_EVIDENCE decisions.
- Remaining: API/CLI endpoints, richer trace state checks, repeated-trial comparisons and packaging smoke test in a clean environment.

## Phase 4/5 — partial

- Added `/api/v1/comparisons` for deterministic baseline/candidate reports.
- Added a Swift Package SwiftUI macOS companion that connects to `/api/runs` and handles disconnected states.
- Remaining: full dashboard views, authentication for hosted mode, Keychain storage, offline report loading, and Xcode build verification.

## Provider compatibility

- Added a provider selector and session-only API-key entry for OpenRouter, OpenAI, Groq, Together AI, DeepSeek, Mistral, and custom OpenAI-compatible services.
- Provider verification and model discovery now use the selected service's HTTPS base URL while preserving the existing OpenRouter flow.

## Design

The core engine is dependency-light and lives under `backend/ai_eval/core` and `metrics`. Metrics return typed evidence; the runner owns status aggregation and converts metric exceptions to `error`. The legacy evaluator remains as a compatibility layer while API, CLI, web and macOS clients migrate to the shared result schema.
