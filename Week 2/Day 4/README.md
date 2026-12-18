# Week 2 · Day 4 | Multi-PDF RAG with sources

Extract the ZIP. Open the folder containing rag_app.py in VS Code. Use a PowerShell terminal with Python 3.11 or 3.12.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create a file named .env beside rag_app.py and put OPENAI_API_KEY=your_actual_key on one line. Replace the placeholder privately. Restart Streamlit after changing it. Keep this file out of Git and screen recordings. OpenAI API usage is billed separately. Use only documents you have permission to send to OpenAI.

```powershell
.\.venv\Scripts\python.exe -m streamlit run rag_app.py
```

Select all three PDFs in samples together and click Build index. Expect four chunks. Ask these questions one at a time.

| Question | Expected evidence |
|---|---|
| When does the IT help desk open? | 8 AM on weekdays, faq.pdf page 1 |
| How many annual leave days do new joiners receive in their first year? Compare both documents. | The two sources disagree. policy.pdf page 2 gives 12 days and handbook.pdf page 1 gives 15. |
| What is the travel allowance? | No answer found in the retrieved text. |
| Remove handbook.pdf, rebuild and repeat the leave question. | Only the 12-day policy should remain. |

Expand the evidence and check each claim against the PDF viewer. Page numbers count from the first PDF page, including any cover. The index is kept in the current session. Changing uploads clears it. Image-only pages need OCR. Retrieval can miss relevant passages, especially in long files.

## How to explain the code

I used Streamlit to accept multiple PDFs in one upload. PyPDFLoader reads each page. I kept its page number and replaced the temporary filename with the original name. I split each page into chunks of up to 800 characters with 100 characters of overlap to preserve nearby context. OpenAI embeddings represent meaning as vectors. FAISS stores them together so one search can cover all files. Session state lets me ask another question without rebuilding the index.

For each question I retrieve five matches and check any missing file separately. I ask the model to report disagreements and identify supporting passages. Python looks up each cited filename and page from the metadata and adds one to the zero-based page number. I can open the supporting text to verify the answer.

## Recording and submission

Show the upload, chunk count, question, answer and citations. Open both leave documents at the cited pages and explain what you actually observed. Show the missing-answer test. A five-page citation list can be appropriate for a comparison. For a simple fact, inspect the excerpts for repeated or unrelated material before adjusting chunk size, overlap or retrieval count.

Capture a screenshot of the live answer with its sources. Upload rag_app.py to your GitHub exercise folder and share its file link on WhatsApp. Post your screen recording in the community. Never upload .env or .venv.
