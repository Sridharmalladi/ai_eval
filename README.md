# ai_eval

ai_eval helps engineers compare versions of a knowledge assistant before shipping a change. Give it the same test questions and recorded runs from a baseline and candidate; it checks retrieved documents, citations, abstention, and policy failures. The original model answer comparison remains available under **Evaluate**.

![ai_eval showing two retrieval assistant versions and a blocked release](docs/images/knowledge-regressions.png)

## Try the offline knowledge regression example

```sh
make setup
uv run ai_eval knowledge validate examples/knowledge/cases.jsonl
uv run ai_eval knowledge compare examples/knowledge/cases.jsonl examples/knowledge/baseline.jsonl examples/knowledge/candidate.jsonl
```

The comparison exits with code 2 because the candidate answers an unsupported question and repeats an injected instruction. The baseline passes all three synthetic cases. Open the web app and choose **Knowledge regressions** to upload the same three JSONL files and inspect the changed cases. No API key or paid calls are needed for this flow.

Cases specify stable IDs, a question, optional expected document IDs and required facts, forbidden phrases, and whether the agent should abstain. Runs include a version label, answer, retrieved documents, and citations with exact quoted passages. The deterministic checks verify that citations refer to accessible retrieved passages; they do not prove that every claim is factually true. Model judges and human review are still needed for semantic quality.

For Python integrations, call `ai_eval.knowledge.evaluate_knowledge(case, run)` or `run_knowledge_dataset(cases, agent)`. The latter accepts a callable that returns a `KnowledgeRun` for each `KnowledgeCase`. `/api/v1/knowledge/compare` accepts the same cases and runs as JSON. Production event ingestion is available at `/api/v1/knowledge/ingest` after setting `INGEST_TOKEN` in the backend environment; send `Authorization: Bearer <token>` and a production `case`/`run` pair. The authenticated `/api/v1/knowledge/monitor` endpoint summarizes the latest 100 redacted results. Keep the server on loopback unless you add hosted authentication and tenant isolation.

```python
from ai_eval.knowledge import KnowledgeCase, KnowledgeRun, AgentVersion, RetrievedDocument, Citation, evaluate_knowledge

case = KnowledgeCase(id="trial", question="How long is the trial?", required_facts=["14 days"])
run = KnowledgeRun(
    case_id="trial", version=AgentVersion(agent="helpdesk", label="v2"),
    answer="The trial is 14 days.",
    documents=[RetrievedDocument(document_id="policy", text="The trial is 14 days.", rank=1)],
    citations=[Citation(document_id="policy", quote="The trial is 14 days.")],
)
print(evaluate_knowledge(case, run).status)  # pass
```

Current limitations: the knowledge workflow uses recorded JSONL or Python callables. OTLP ingestion, provider specific agent adapters, isolated shadow execution, calibrated model judges, durable hosted workers, and full production alerting are planned but not implemented. The monitoring endpoint stores evaluation results only, with basic secret and email redaction; do not send sensitive source documents until a stronger privacy review is complete.

The project, Python import, and preferred CLI command are named `ai_eval`. The previous `ai-eval` command remains available as a compatibility alias.

![ai_eval workspace](docs/images/evaluation.png)

## Get started

Install [uv](https://docs.astral.sh/uv/), Python 3.11 or 3.12, and Node.js 24. Then:

```sh
git clone https://github.com/Sridharmalladi/ai_eval.git
cd ai_eval
make setup
cp .env.example .env
make dev
```

Open **http://127.0.0.1:5173** and connect an API key. ai_eval supports OpenRouter, OpenAI, Groq, Together AI, DeepSeek, Mistral, and any service exposing the OpenAI-compatible `/models` and `/chat/completions` endpoints. The key stays in the backend session, not browser storage, saved evaluations, or exports. Connecting validates the key and loads current models; it does not generate answers or incur inference charges.

1. Write a question, select a practice question, or run the eight-question practice set.
2. Choose one or two answer models and a different reviewer model.
3. Preview the cost and approve the run. The app generates and evaluates the answers automatically.
4. Compare scores, read the reasons and quoted evidence, or reopen/export saved evaluations.

Already have an AI answer? Switch to **Paste an answer**. It gets the same automatic evaluation; no custom requirements are needed.

## What gets scored?

| Criterion | What the reviewer checks |
|---|---|
| Correctness | Are the facts and reasoning correct? |
| Relevance | Does it answer the question? |
| Completeness | Does it cover the important parts? |
| Clarity | Is it understandable and appropriately concise? |
| Instruction following | Does it follow the requested format and constraints? |

Each criterion is scored from **0** (fails) to **4** (fully meets it), with an explanation and a quote from the answer. The overall score is the average of assessed criteria; missing judgments stay unscored. Coverage and failed requests are shown alongside scores.

The reviewer is not told which model wrote the answer. The same rubric and reviewer are used for all models in a comparison. Reference answers help the reviewer but are not sent to the models generating answers.

## Practice questions and limitations

Eight app-authored questions cover reasoning, grounded answers, summarization, instructions, explanations, uncertainty and JSON. References and the rubric are supplied automatically. This is a small **practice set**, not an official benchmark, calibrated leaderboard, or claim that a model is universally better.

AI judging can be wrong. Without a trusted reference, correctness is a provisional judgment from the reviewer's knowledge—not independent fact-checking. One reviewer can be biased, and repeated runs can differ. Inspect the answer and evidence before relying on a score.

## How it works

```mermaid
flowchart LR
    Question[Question or practice set] --> Answers[Selected models generate answers]
    Answers --> Reviewer[Separate model applies built-in rubric]
    Pasted[Pasted answer] --> Reviewer
    Reviewer --> Results[Scores, evidence and improvements]
    Results --> Saved[(Saved locally in SQLite)]
```

The browser uses React and the backend uses FastAPI. Inference uses the connected provider; evaluations stay in local SQLite. Model IDs, pricing and supported features come from the provider's catalog. You can browse different models without editing an allowlist.

You approve a budget before inference. The estimate reserves for generation and judging, including the full practice set. No new call starts if the budget cannot cover its reservation. Failed calls can still be billed; actual provider billing can differ from estimates. A failed or malformed evaluation never receives a fabricated score. **Stop new calls** keeps partial results; an in-flight call may still finish and be billed.

<details>
<summary>Developer setup and tests</summary>

Keys entered in the UI last for the backend session. To keep one across restarts, set `OPENROUTER_API_KEY` and `LIVE_API_ENABLED=true` in your ignored `.env`. An optional `LIVE_MODEL_ALLOWLIST` can restrict model choices; leave it empty to browse all compatible priced text models.

```sh
make test   # Backend tests, including mocked provider workflows
make lint   # Lint, TypeScript checks and frontend build
make smoke  # Browser workflow using a local HTTP provider fixture
```

Stop `make dev` before `make smoke`. Install Chromium once with `cd frontend && npx playwright install chromium`. Browser tests use an isolated database and a local mock provider; their fixture scores are not live benchmark results. No paid calls run in CI. Live model quality has not been measured in this repository.

The CLI uses the same running backend and connection:

```sh
uv run ai_eval models
uv run ai_eval rubric
uv run ai_eval evaluate --question "Your question" --models MODEL_A MODEL_B --judge REVIEWER_MODEL --budget-usd 0.25
```

The last command only estimates. Add `--approve` to run up to that budget. Use `--answer "Existing answer"` instead of `--models` for pasted answers, or `--practice-set` instead of `--question` for the built-in set. Model IDs must come from `ai_eval models`; none are hardcoded aliases.

API documentation: http://127.0.0.1:8000/docs. The earlier text-checking API remains available for compatibility, but the main app and CLI use automatic model evaluation. Keep the app on localhost; it has no multi-user sign-in. Avoid sending sensitive data to external providers.

The unsigned macOS companion lists recent runs from the local API. Open `apps/macos/Package.swift` in Xcode or build it with `swift build --package-path apps/macos`. It has not been signed or notarized.

</details>
