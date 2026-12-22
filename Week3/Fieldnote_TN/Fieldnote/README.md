# Fieldnote | Tamil Nadu Scheme Finder

One question, one answer with links to government records. This is an independent learning project. The included 53 public records came from the supplied project snapshot. They cover one agriculture department, with 35 farmer and 18 manufacturer records. Extraction date and current availability are unknown. Check the linked government pages before relying on amounts or eligibility.

![Desktop answer](docs/desktop.png)

## Start here • Windows 10/11, Python 3.12 x64

1. Extract the whole ZIP to a **new folder**, e.g. F:\Fieldnote. Keep the original project unchanged. Open the extracted Fieldnote folder containing start.py in VS Code.
2. Double-click Start-Demo.cmd or use the commands below. Initial dependency downloads require internet and may take several minutes. The demo then works locally without a key, hosted database or LLM download. It still uses real NeMo regex rails.
3. Open http://127.0.0.1:8501 and choose Gypsum subsidy. Look for two source links and ₹750 per hectare in the extracts. Open Explore graph connections, then Quality report. The included example report is a past demo run. Ctrl+C stops a local run.

~~~powershell
py -3.12 -m venv .venv-demo
.\.venv-demo\Scripts\python.exe -m pip install -r requirements.txt
.\.venv-demo\Scripts\python.exe -m pip check
.\.venv-demo\Scripts\python.exe start.py
~~~

Use the browser to ask questions. PowerShell is for commands. No activation is needed with explicit interpreter paths. If you edit dependencies, repeat installation explicitly. The Windows launcher was supplied for convenience and was not tested on Windows here.

## Two execution settings, one user-facing pipeline

| | Demo | Live |
|---|---|---|
| Retrieval | Weighted word overlap, title boost and local NetworkX graph | MiniLM embeddings, Neo4j cosine vector index and outgoing relationships |
| Answer | Top matching source extracts | One OpenAI Responses API call for an accepted question with evidence |
| Data | fixtures/schemes.json | Existing Aura or a separately published snapshot |
| External costs | None for inference | OpenAI usage, database and optional tracing charges may apply |

No FAISS dependency or pipeline switch. This build uses Neo4j for both live vector and graph operations. The offline scores are word-ranking weights. Neither kind of score measures truth. The UI retains session history but each question is independent. Empty filters are hidden.

~~~mermaid
flowchart TD
  P[Playwright] --> S[Staged records]
  S --> V[Chunk and embed]
  V --> D[(Neo4j)]
  U[Streamlit] --> A[FastAPI]
  A --> I[Input checks and NeMo]
  I --> R[Vector search and graph traversal]
  D --> R
  R --> E[Evidence checks]
  E --> G[OpenAI]
  G --> O[NeMo and citation checks]
  O --> U
  A -.-> L[LangSmith timings]
  Q[Separate evaluator] --> A
  Q --> T[Reports]
~~~

## Live setup • reuse your existing Neo4j first

Keep the demo and evaluation environments separate. Live mode installs CPU PyTorch and Transformers and downloads the embedding model on first startup. Allow space for large downloads. Use the existing graph without running refresh if its 53 Scheme nodes already have embeddings.

~~~powershell
py -3.12 -m venv .venv-live
.\.venv-live\Scripts\python.exe -m pip install -r live.txt
.\.venv-live\Scripts\python.exe -m pip check
if (!(Test-Path .env)) { Copy-Item .env.example .env }
~~~

Edit .env locally. Set MODE=live, NEO4J_URI (neo4j+s:// for Aura), NEO4J_DATABASE, NEO4J_USERNAME, NEO4J_PASSWORD and OPENAI_API_KEY. Choose an accessible OPENAI_MODEL. Never paste keys in chat. Stop any running demo first. Existing exported shell variables take precedence over .env. Use a read-only database account for search when possible.

~~~powershell
.\.venv-live\Scripts\python.exe start.py
~~~

The existing graph must have Scheme nodes with name, source_url, embedding, embedding_model, description, how_to_apply and funding_pattern. Use the exact model name in config/project.yml. The index scheme_embedding_index must be ONLINE on Scheme.embedding with cosine similarity and matching dimensions (384 for the configured model). See docs/checks.cypher. The application uses db.index.vector.queryNodes. Ensure your server exposes this procedure. Unknown startup data, model changes or missing credentials fail closed. /ready checks startup state only. /health does not validate paid credentials.

For a fresh database, install live dependencies, set credentials and explicitly publish the supplied snapshot once before starting. This writes to your database. A separate development database is preferable.

~~~powershell
.\.venv-live\Scripts\python.exe -m scripts.refresh --fixture --publish
~~~

### Refresh from the official site

Only run with permission. Review terms, permitted scope and robots first. This adapter is for the TN static HTML tables. It rejects redirects, blocks non-document downloads and stops for restricted pages. If an authorized site requires JS assets, redirects or login, this collector needs adaptation. Browser installation is needed only for scraping and browser tests.

~~~powershell
.\.venv-live\Scripts\python.exe -m playwright install chromium
.\.venv-live\Scripts\python.exe -m scripts.refresh --inspect --headed
~~~

Inspect data/staging/listing.png, listing.txt, links.json and sample.json. Without --headed it runs headlessly. The complete refresh command after inspection is below.

~~~powershell
.\.venv-live\Scripts\python.exe -m scripts.refresh --resume --publish
~~~

For subsequent new refreshes use python -m scripts.refresh --publish in the live environment. Omit --publish to stage only. --retry-failed retries recorded failures, --resume also continues unattempted links. Never run two refresh jobs together. Review failed.json and changes.json. Missing IDs block publication unless reviewed and explicitly accepted with --accept-missing. Raw progress remains in progress.json. Versioned records and cached embeddings prevent changing the serving dataset during staging. Restart the API after promotion. Old snapshots and indexes are retained and consume Aura space. Back up data/active.json before changing it. Restore the previous file and restart to roll back. With no active manifest the legacy graph is selected. Do not share a data directory between different databases.

The importer rechecks all discovered pages, hashes records, chunks long text by tokens with 28-token overlap and title context, caches embeddings and publishes new TNScheme and TNChunk nodes under versioned labels. It verifies count and index readiness before promoting. A failed publish can leave unused staged graph nodes. No automatic destructive cleanup. Existing Scheme nodes remain untouched. A complete legacy record is returned for each matched scheme rather than a truncated embedding input.

## Testing and evaluation

From the project root, with the demo running, use another PowerShell terminal.

~~~powershell
.\.venv-demo\Scripts\python.exe -m unittest discover -s tests -v
.\.venv-demo\Scripts\python.exe run_evaluation.py
~~~

The unit suite intentionally simulates a database failure. A logged ValueError during the 503 test is expected. NeMo may emit a deprecation warning. Look for the final OK. The offline evaluation runs 14 development cases against the actual HTTP service. These same cases guided tuning. They are not a held-out accuracy estimate. See fixtures/golden.json. IDs are hashes of URLs. Update references after any source change. Exact-match checks cover expected records and selected numbers, not every factual claim.

For browser tests, stop both services, install live dependencies and Chromium, then run the following from the root. The first test intercepts network responses locally. The second starts its own demo servers on 8000 and 8501 and writes screenshots.

~~~powershell
.\.venv-live\Scripts\python.exe -m scripts.check_scraper
.\.venv-live\Scripts\python.exe -m scripts.browser_smoke
~~~

### Paid evaluation only when ready

Run the live server first. Use a separate evaluation environment to avoid the earlier Click conflict. This evaluator calls HTTP, never imports the app stack. The live suite sends 14 requests. Up to 14 answer calls are possible. --judge adds five DeepEval metrics on up to eight supported cases, up to 40 metric executions. Each can make multiple paid requests. Omit --judge to skip judges. No paid evaluations run on page refresh.

~~~powershell
py -3.12 -m venv .venv-eval
.\.venv-eval\Scripts\python.exe -m pip install -r eval.txt
.\.venv-eval\Scripts\python.exe -m pip check
.\.venv-eval\Scripts\python.exe run_evaluation.py --live --judge
~~~

Inspect reports/evaluation.json, evaluation.csv, evaluation.html and details.json. Back up previous reports before reruns. Judge threshold 0.70 is provisional. Faithfulness and relevancy use the generated answer and original ranked evidence. Contextual precision and recall use the reference answers. Contextual relevancy checks the evidence. p50/p95 include blocked requests. Compare timing only on like-for-like runs. Files can contain public text and model outputs. Do not commit private reports.

## API and tracing

Open http://127.0.0.1:8000/docs or import docs/postman.json into Postman Desktop. GET /health, /ready, /filters, /stats. POST /ask accepts a question, optional filters matching /filters and top_k from 1 to 10. The response contains status, evidence, citations, stage times, token count when available and request ID.

~~~powershell
$body = @{question='What is the subsidy for gypsum?';top_k=5;filters=@{beneficiaries='Farmers'}} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ask -Body $body -ContentType 'application/json'
~~~

Optional live tracing uses TN_TRACE=1, LANGSMITH_API_KEY and LANGSMITH_PROJECT. Restart. The app sends a single summary run containing stage timings, status, counts and request ID, excluding raw questions, text, credentials and answers. Embedding time is nested in search time. This is metadata tracing, not a full prompt recording. Leave other instrumentation off for privacy. A configured flag does not prove a trace arrived.

NeMo checks in config/config.yml run on input, evidence and output. src/guardrails.py handles additional pattern and citation checks. Pattern checks can miss paraphrases and reject harmless text. Numeric presence does not validate units, association or legal eligibility. The live cutoff MIN_SIMILARITY defaults to 0. Calibrate using relevant and unrelated examples before increasing it. This is a local educational app. Keep endpoints private. Authentication, access policies, TLS and rate limits are required before any public deployment.

## Docker Compose

Use recent Docker Desktop with Compose v2.24+ on Linux containers. Default demo startup needs no credentials. Leave MODE unset or set to demo. Open localhost:8501. The report folder mounts read-only into the UI.

~~~powershell
docker compose config --quiet
docker compose up --build
~~~

For live use the configured .env and MODE=live. The API image builds the live target, the UI uses the smaller demo dependency set. Optional local graph instead of Aura requires a strong NEO4J_PASSWORD, NEO4J_USERNAME=neo4j and NEO4J_URI=bolt://graph:7687 inside Compose. Start graph first and wait for database readiness, then populate it. The graph profile is unnecessary for Aura.

~~~powershell
docker compose --profile local up -d graph
docker compose --profile ingest build refresh
docker compose --profile ingest run --rm refresh --fixture --publish
docker compose up -d --build api ui
docker compose --profile qa run --build --rm evaluate --live --judge
docker compose down
~~~

Only run paid evaluation intentionally. For demo evaluation omit --live --judge. Keep volumes on shutdown. Docker files are provided but Docker could not be executed in the build workspace.

## File map and troubleshooting

| Location | Role |
|---|---|
| start.py, app.py, api.py | Launcher, Streamlit, FastAPI |
| config/project.yml, scripts/refresh.py | Source scope, fields, ingestion |
| src/core.py, src/live.py | Demo catalog and live services |
| config/config.yml, src/nemo_checks.py | NVIDIA NeMo checks |
| fixtures, tests, reports | Public snapshots, test inputs, results |
| docs | Screenshots, Postman, Cypher, submission material |
| requirements.txt, live.txt, eval.txt | Separate Python 3.12 pins |

| Symptom | First action |
|---|---|
| No module named nemoguardrails | Use the explicit demo or live interpreter. Run its pip check. |
| Click conflict | Keep DeepEval in .venv-eval. Never merge the three requirements files. |
| Browser unavailable | Check ports 8000 and 8501, open /ready, inspect API startup messages. |
| No scheme answers | Clear filters. Check snapshot version and test a named scheme. |
| Slow first live run | Allow model download and startup. Look at the timing breakdown on a second question. |
| Live source unavailable | Keep the saved demo. Review allowed hosts, permission, redirects and selectors. |

To adapt another website, update config/project.yml, URL validation and the parser including robots checks. Replace the domain fields, graph mappings, UI examples, prompts and golden cases together. Review any new data before publication. Check git status and git diff --cached before committing. Never include .env, private test data or model caches.
