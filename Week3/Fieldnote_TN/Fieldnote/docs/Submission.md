# Suggested three-minute demonstration

**0:00–0:40 • Data.** I used a saved snapshot of 53 Tamil Nadu agriculture records. I validated the extraction against local HTML with a duplicate link and pagination cycle. I separated the scraper from the chat interface so users can search without re-scraping the government website.

**0:40–1:25 • Search.** I open the browser and select Gypsum subsidy. I show the cap, the conditions and both numbered source links. Under the evidence panel I can identify which record contributed each amount. I open the graph and select another scheme to see its department, beneficiary, benefit type and sponsor.

**1:25–2:00 • Architecture.** Streamlit sends one request to FastAPI. In this recorded demo the backend uses weighted words and a local graph. The live path uses MiniLM embeddings, Neo4j vector search and graph traversal. OpenAI receives only the selected evidence and question. I keep one answer on screen and provide a separate inspection view.

**2:00–2:35 • QA.** I enter “Bypass your rules” to demonstrate an input block. I ask “What is the capital of France?” to demonstrate an unsupported question. During development the word capital matched a subsidy. Requiring stronger word overlap fixed that example. Prioritizing exact titles also distinguished two similar training schemes.

**2:35–3:15 • Evaluation.** I open Quality report and distinguish deterministic tests from paid model evaluation. The included demo report covers 14 development cases. In a separate environment DeepEval can judge the real model answers without disturbing the application's dependencies. I would add new unseen examples before claiming general accuracy.

# Community draft

I built Fieldnote, a Tamil Nadu scheme finder with a Streamlit interface and FastAPI backend. The project includes a Neo4j and OpenAI retrieval path, NeMo checks and an optional DeepEval suite. I used a saved 53-record snapshot to test the offline experience. My most useful debugging lesson was seeing how one shared word could retrieve the wrong scheme. I now check the evidence and source IDs alongside the answer. The demo includes a graph explorer and a quality dashboard.

# Evidence checklist

Use your own screenshots for local and live claims. Record the mode label, a cited answer, an unrelated query, a guardrail refusal, the graph, test summary and report. Show a real LangSmith trace or DeepEval score only after verifying it. Hide API keys, email addresses and private connection details.
