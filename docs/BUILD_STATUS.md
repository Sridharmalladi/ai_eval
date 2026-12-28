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

## Knowledge regression workflow

- Added versioned knowledge cases and runs, content hashing, exact citation validation, expected document recall, access checks, explicit abstention, and case severity.
- Added a three case synthetic dataset with baseline and candidate traces; candidate has two regressions and is blocked by the gate.
- Added offline CLI validate/run/compare, versioned evaluate/compare API, and a web comparison view.
- Added token protected ingestion of redacted production results and a recent result summary. This is an initial local monitoring path, not hosted production monitoring.
- Still missing from the full proposal: OTLP, framework adapters, isolated shadow mode, model judges, human calibration, robust hosted auth/tenant separation, migrations/workers, alerts, and expanded Mac UI.
- Verification: `make test` — 48 passed; `make lint` — passed; `make smoke` — passed for knowledge and legacy model flows; `uv build` — wheel and sdist built; isolated wheel import/evaluation — passed.
- Screenshot captured from the running app with synthetic data: `docs/images/knowledge-regressions.png`.
- Cleanup: CLI and API comparison now use one case matching/evaluation path; reformatted the retrieval code and split the web trace view into a reusable result panel. Removed ignored build/test output after verification. No tracked source or fixture was unused.
- Naming: project branding, preferred CLI, frontend package, API title, exports, macOS target, CI labels, README and screenshots use `ai_eval`. The `ai-eval` CLI alias remains for existing users; Python package tooling normalizes the distribution name to `ai-eval` in `uv.lock`.
- Follow-up cleanup: removed the duplicate macOS README after moving its build note into the root README; consolidated sync/async runner status handling and verified the async metric error path. `make test` — 49 passed; `make lint` and `make smoke` — passed.

## Design

The core engine is dependency-light and lives under `backend/ai_eval/core` and `metrics`. Metrics return typed evidence; the runner owns status aggregation and converts metric exceptions to `error`. The legacy evaluator remains as a compatibility layer while API, CLI, web and macOS clients migrate to the shared result schema.
