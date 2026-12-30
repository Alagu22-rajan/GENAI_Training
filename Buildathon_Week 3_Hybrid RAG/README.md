# PaddyAI | Tamil Nadu paddy schemes

## Start on Windows
Extract the complete archive into a writable folder. No earlier download is required. Use Python 3.12 x64 with the Windows py launcher. Double-click Start.bat beside app.py. It creates or reuses .venv, checks NumPy, installs missing requirements and starts Streamlit at http://127.0.0.1:8501. Close other Python processes using this environment before repairs. Stop the server with Ctrl+C.

Keep your existing .env private. Optionally copy .env.example to .env and set OPENAI_API_KEY or use the sidebar. Never commit credentials. Internet is needed for the first package and model downloads (roughly 182 MB for both models together). Reuse an existing .model folder from this app to avoid downloading the models again. The included schemes.md means no scraping is needed to start.

## Manual alternative in VS Code CMD
Run from the folder containing app.py. Skip the first line if the project already has a Python 3.12 virtual environment.

    py -3.12 -m venv .venv
    .venv\Scripts\activate
    python -m pip install -r requirements.txt
    python -m pip check
    python -m streamlit run app.py --server.address 127.0.0.1

If NumPy fails to import, stop Streamlit, follow the repair commands in requirements.txt, then restart. For a fresh portal snapshot run python scrape.py before starting. Confirm the new headings and values before relying on them. Historical source https://agritech.tnau.ac.in/expert_system/paddy/Schemes.html#cs

## How it works

There are two switches. Use either method independently or both for Hybrid. With both disabled chat pauses. The slider limits final facts, except complete scheme listings. Open Sources and relationships to see the evidence. Run the last question again after changing modes.

Vector RAG uses the existing MiniLM/FAISS index. NetworkX follows scheme relationships. When both are enabled the existing engine merges candidate rankings using reciprocal rank fusion. The application does not activate TF-IDF or BM25. A local cross-encoder (cross-encoder/ms-marco-MiniLM-L-6-v2) reranks candidate pairs. The first launch downloads about 91 MB to .model/ranker from Hugging Face. If unavailable, retrieval order is retained with a warning. The existing FAISS model is reused if present. Downloading it for the first time requires another 91 MB.

The application checks subjects and requested relationships using English rules. If evidence is rejected it tries distinct wording variants, up to three searches total. See Search details for terms and counts. Corrections use a small glossary. They can miss synonyms or change the intended meaning. This is a corrective retrieval and self-review workflow, not a trained Self-RAG model. Scheme listings use section metadata.

Without a key the app shows the closest source excerpt or matching contacts. With OPENAI_API_KEY set in .env or the sidebar, OpenAI receives the question and evidence for a draft, followed by at most one review request if citations are valid. These calls can incur charges. Unsupported drafts fall back to a source excerpt. Verify units, historical dates and conditions in the original TNAU portal. No automatically generated answer or review guarantees correctness.

## Quick check

1. Ask “Production incentive for hybrid rice seeds”. S05.4 is the historical production entry. S05.5 is distribution.
2. Ask “What financial support is available for growers who produce crossbred paddy planting material?” Check the retry wording. The glossary interprets this as hybrid rice seeds, an assumption you should confirm.
3. Ask “Who should I contact for the Seed Village Scheme?” Open the graph in Sources and relationships.
4. Try “What is the subsidy for purchasing a BMW car under Tamil Nadu paddy schemes?” Expect insufficient evidence.

Run python test_app.py for local regression checks with real retrieval models and mocked OpenAI responses. The optional compare.py command compares baseline BM25 and FAISS rankings without the app's correction or reranking steps.
