# Screenshot index — BillSense

> **RULE FOR THE REPORT: refer to these images only as "Fig. N" with the suggested caption. Do not put image file names, log file names, script names or folder paths in the report text or captions.** The names below are only for locating the files.

All images come from the **real running project** on 2026-12-03 (MacBook Air, Apple M4, 16 GB, macOS 27.2.1). Nothing was drawn, mocked or edited.

## How they were captured

**Browser screenshots (01–12)**
- Tool: Playwright 1.49.1 driving the installed Google Chrome (headless).
- Window: 1440×900 CSS px at 2× scale, so the files are 2880 px wide.
- "Full" images (06, 09, 10, 11) use a taller window, so the whole scrollable content fits in one image.
- Script: `capture.mjs` in the session scratchpad (not part of the repo).

**Terminal images (13–18)**
- Each command was run for real. Its exact output was saved as text in `report_assets/terminal_logs/`.
- That text was then rendered as a terminal-style image. The text is unchanged.

**Hidden element**
- Only one thing was hidden: the Next.js **dev-mode badge** (the round "N" button in the corner). It is injected by `next dev` and is not part of the app's UI.

**Setup during capture**

| Part | What was used |
|---|---|
| Frontend | The project's real Next.js dev server (`make dev`), http://localhost:3000. |
| LLM | Local **qwen3:8b via Ollama** (`.env`: `LLM_BACKEND=ollama`). A full 16-bill summarization job was using the same Ollama server at the same time, so response times are slower than an idle machine would give. |
| Vector database | **Local Chroma** (`chroma_db/`: 16 collections, 569 vectors). |
| Summaries shown | The cloud-model (Groq, `qwen/qwen3.8-27b`) summaries in `data/summaries/`. |

**Why local Chroma was used for screenshots 01–11**
- The configured **Qdrant Cloud cluster was unreachable**. The TLS connection was reset; other sites worked. The user's own backend on :8000 failed with `[Errno 54] Connection reset by peer`.
- So an identical copy of `src/` + `backend/` was run on **:8001** with `QDRANT_URL` removed. This is the built-in fallback documented in `src/db.py`: "Leave empty for local Chroma fallback".
- The browser sent the frontend's API calls to :8001.
- Code, data, LLM and frontend are the project's own. Only the vector store backend differs from the Qdrant setup.

---

## UI screenshots

### 01_home_page.png
- **Shows:** start page. The left sidebar lists 16 bills grouped by year (2019–2026), with a count per year. The first bill (Banking Regulation Amendment Bill 2020) is selected. The "Ask a Question" tab shows the search box, the top-k badge (default **3**) and 6 suggested questions for banking bills.
- **Proves:** bill browsing by year (`frontend/src/app/page.tsx`), automatic bill discovery from `data/chunks/` (`backend/api.py` `/api/bills`), topic-based example questions (`getExampleQueries`).
- **Steps:** open http://localhost:3000 and wait for the bill list.
- **Caption:** *Fig. X. BillSense home screen: bills grouped by year in the sidebar, question box with suggested queries.*

### 02_bill_selected_example_questions.png
- **Shows:** Digital Personal Data Protection Bill 2023 selected. The suggested questions change to data-protection topics (penalties, consent, data-principal rights, government exemptions, Data Protection Board, children's data).
- **Proves:** per-bill suggested questions.
- **Steps:** click "Digital Personal Data Protection…" in the 2023 group.
- **Caption:** *Fig. X. Bill-specific suggested questions for the Digital Personal Data Protection Bill 2023.*

### 03_top_k_selector.png
- **Shows:** the top-k menu open with options "2 sources", "3 sources", "5 sources"; 5 is selected.
- **Proves:** the user chooses how many chunks are retrieved (`QueryForm.tsx`, options `[2, 3, 5]`, sent as `top_k` to `/api/stream`).
- **Steps:** click the stack icon left of the search box and choose "5 sources".
- **Caption:** *Fig. X. Selecting the number of retrieved sections (top-k) for a query.*

### 04_answer_streaming.png
- **Shows:** the answer for "What are the penalties for data breaches?" **while it is being written**. The status line reads "Generating answer…" and the first bullet has appeared.
- **Proves:** token streaming over Server-Sent Events (`backend/api.py` `/api/stream` → `frontend/src/hooks/useRAGStream.ts`).
- **Steps:** with top-k = 5, click the suggested question "What are the penalties for data breaches?"; captured once more than 250 characters had streamed in.
- **Caption:** *Fig. X. Streaming answer generation: the answer appears token by token while the status line shows the current stage.*

### 05_answer_complete.png
- **Shows:** finished answer with status "Complete" and the app's own timer **92.05 s**. The answer is bulleted with section citations such as [Section 8(1)], [Section 10(1)], [Section 32(1)], [Section 33(2)(a)].
- **Proves:** cited answers in plain language (`RAG_PROMPT` in `src/generate.py` / `backend/api.py`).
- **Steps:** same query as 04, after completion.
- **Accuracy note (manual check against `data/extracted/Digital_Personal_Data_Protection_Bill_2023.txt`, Schedule):**
  - Some amounts/citations are **wrong**. Example: the Schedule says a breach of Data Principal duties (section 15) "May extend to ten thousand rupees", but the answer says 200 crore.
  - Cause: the penalty table was extracted as two separate columns, so the rows no longer line up.
  - Use this as a limitation example, not as a correct answer.
- **Caption:** *Fig. X. Completed answer with section citations (local qwen3:8b, 92 s while a background summarization job shared the model).*

### 06_answer_with_sources_full.png
- **Shows:** the whole result page for the query in 04/05: full answer plus the Sources table (5 retrieved sections).
- **Proves:** end-to-end RAG output — retrieval, generation and source display together.
- **Steps:** same as 05; captured with a taller window.
- **Caption:** *Fig. X. Full question-answering result: generated answer followed by the retrieved source sections.*

### 07_sources_table.png
- **Shows:** close-up of the Sources table: rank, merged section headers (joined by " | "), preview, relevance badge.
- **Proves:**
  - Retrieved sections are shown to the user for checking.
  - Merged chunks span several sections (`merge_small_chunks`, `src/chunking.py`).
- **Bug visible:** the badge reads **"0.5%"** for a similarity of 0.4989. The code computes `(1 - distance).toFixed(1)%` (`SourcesSection.tsx`), so it should say about 50%. **Fixed on 2026-12-03** (now `Math.round((1 - distance) * 100)%`); this screenshot shows the old behaviour.
- **Steps:** same query; element screenshot of the Sources card.
- **Caption:** *Fig. X. Retrieved source sections with relevance scores (note: display shows similarity as a fraction followed by "%").*

### 08_bill_summary_tab.png
- **Shows:** the "Bill Summary" tab for the DPDP Bill 2023: generated summary with "1. Executive Summary" and the start of "2. Key Provisions".
- **Proves:** hierarchical bill-level summary shown in the UI (`/api/bills/{id}/summary`, `SummarySection.tsx`). Source file: `data/summaries/Digital_Personal_Data_Protection_Bill_2023.md` (Groq `qwen/qwen3.8-27b`).
- **Steps:** select the DPDP bill and click "Bill Summary".
- **Caption:** *Fig. X. Plain-language bill summary generated by hierarchical summarization.*

### 09_bill_summary_full.png
- **Shows:** the full DPDP summary page (very tall image) with its sections: Executive Summary, Key Provisions, Rights & Obligations, Penalties & Enforcement, Exceptions/Limitations, Key Definitions.
- **Proves:** the summary follows the 6-part structure required by `BILL_PROMPT` (`src/summarize.py`).
- **Steps:** as 08, taller window.
- **Caption:** *Fig. X. Complete generated summary of the Digital Personal Data Protection Bill 2023.*
- **Note:** better suited to an appendix, or crop it.

### 10_answer_bharatiya_nyaya_sanhita.png
- **Shows:** Bharatiya Nyaya Sanhita 2023, query "What is the punishment for murder?", top-k 3. App timer **84.37 s**. The answer cites Sections 103(1), 103(2), 104, 110, 250, 102. The Sources table lists sections 102/104/105/107/108, 110, 250–252.
- **Proves:** works on a large bill (145 pages, 90 chunks).
- **Accuracy note (checked against `data/extracted/Bharatiya_Nyaya_Sanhita_2023.txt`):**
  - Correct: Section 103(1) ("death or imprisonment for life, and … fine") and 103(2) (group of five or more).
  - Mislabelled: the bullet citing Section 110 calls it "culpable homicide not amounting to murder" (that is Section 105). Section 110 is about doing an act with the intention or knowledge that would make it culpable homicide not amounting to murder if death were caused — an attempt. The penalty figures quoted (up to 3 / 7 years) match Section 110.
- **Steps:** select "Bharatiya Nyaya Sanhita 2023", click the suggested question "What is the punishment for murder?".
- **Caption:** *Fig. X. Question answering on the Bharatiya Nyaya Sanhita 2023 with cited sections.*

### 11_edge_case_out_of_scope_question.png
- **Edge case:** a question that the selected bill does not cover. Telecommunications Bill 2023, query "What is the punishment for murder?". App timer **57.18 s**.
- **Shows:** the model correctly says the context "does not mention anything about the punishment for murder". It then adds outside knowledge ("Under the IPC, murder is defined in Section 302…") that is not from the bill.
- **Proves (limitation):** the "no refusals" prompt (commit `1343c18`) lets the model use knowledge from outside the retrieved text.
- **Steps:** select "Telecommunications Bill 2023", type the question, click Search.
- **Caption:** *Fig. X. Out-of-scope query: the system reports that the bill does not cover the topic but also adds outside knowledge.*

### 12_edge_case_backend_unreachable.png
- **Edge case:** the Q&A request cannot reach the backend.
- **Shows:** Waqf Amendment Bill 2024, query "How is waqf property defined?". The status line shows "❌ Error: Failed to fetch"; the page does not crash.
- **How it was produced:** Playwright blocked the browser's request to `/api/stream` (`route.abort("connectionrefused")`), as if the backend were down. The error text is the app's own handling in `useRAGStream.ts`.
- **Caption:** *Fig. X. Error handling when the backend is unreachable.*

---

## Terminal screenshots (real command output)

### 13_terminal_api_endpoints.png  (text: `terminal_logs/T1_api_endpoints.txt`)
- **Shows:** real responses from the backend on :8000 to `curl` calls:
  - `/api/health` → `{"status":"ok","service":"BillSense"}`;
  - `/api/bills` → JSON list; 16 bills per year: 2026:2, 2025:2, 2024:2, 2023:3, 2022:2, 2021:2, 2020:2, 2019:1;
  - `/api/bills/Telecommunications_Bill_2023/summary` → summary JSON;
  - an unknown bill → `{"detail":"Summary not found for this bill"}` with **HTTP 404**.
- **Proves:** REST API endpoints and 404 handling (`backend/api.py`).
- **Caption:** *Fig. X. Example requests and responses of the BillSense REST API.*

### 14_terminal_pipeline_extract_chunk.png  (text: `terminal_logs/T2_pipeline_extract_and_chunk.txt`)
- **Shows:** real run of pipeline stages 1–2 on all 16 PDFs:
  - pages and characters per bill;
  - for each bill, "Raw → Filtered → Merged" chunk counts. Totals: 3,548 raw → 2,169 after filtering → 569 chunks;
  - wall time **6 s**.
- **Command:** `extract_all_pdfs` + `chunk_all_bills` (the same functions `make extract` / `make chunk` call), written to a scratch folder so the tracked `data/` files were not overwritten.
- **Reproducibility check:** all 16 chunk files produced are **byte-identical** to the committed `data/chunks/*.json` (checked with `cmp`).
- **Caption:** *Fig. X. Ingestion and section-aware chunking output for the 16-bill dataset.*

### 15_terminal_retrieval_top5.png  (text: `terminal_logs/T3_retrieval_top5.txt`)
- **Shows:** top-5 retrieval (no LLM) for two queries, with cosine distance and similarity per chunk.
  - DPDP "penalties for data breaches": best similarity 0.4989 (chunk 8, Chapter VIII penalties).
  - BNS "punishment for murder": best similarity 0.6056 (chunk 30, sections 102–108).
  - Times: 6.84 s for the first query (includes loading the model) and 0.17 s for the second.
- **Command:** a 15-line script calling `src.retrieve.retrieve_relevant_chunks(query, bill, top_k=5)`, run against the local Chroma store.
- **Caption:** *Fig. X. Semantic retrieval with all-MiniLM-L6-v2: top-5 chunks and cosine distances.*

### 16_terminal_local_llm_model.png  (text: `terminal_logs/T4_local_llm_ollama.txt`)
- **Shows:** `ollama --version` (0.40.19); `ollama list` (qwen3:8b, 5.2 GB); `ollama ps` (7.4 GB loaded, **100% GPU**, context **16384**); `ollama show qwen3:8b` (8.2B parameters, **Q4_K_M** quantization, default temperature 0.6, top_p 0.95, top_k 20, Apache 2.0).
- **Proves:** the local LLM setup and its parameters.
- **Caption:** *Fig. X. Local LLM configuration (qwen3:8b served by Ollama on Apple M4).*

### 17_terminal_summary_groq_vs_local.png  (text: `terminal_logs/T5_summary_groq_vs_local.txt`)
- **Shows:** the same bill (Banking Regulation Amendment Bill 2020) summarized by both models:
  - cloud Groq `qwen/qwen3.8-27b`: **1,345 words**;
  - local `qwen3:8b`: **865 words**;
  - both contain all 6 required sections;
  - the first lines of the local summary.
- **Proves:** the local LLM produces summaries with the required structure.
- **Caption:** *Fig. X. Bill summary from the cloud model vs the local model (same bill, same prompts).*

### 18_terminal_local_summarization_run.png  (text: `terminal_logs/T6_local_summarization_run.txt`)
- **Shows:** real run of pipeline stage 4 (`summarize_all_bills`) with the local LLM on the smallest bill (General Insurance Business Amendment Bill 2021, 3 chunks):
  - progress bar: 3/3 sections, about 67 s per section;
  - then the bill-level summary;
  - total **324 s**;
  - output: a **779-word** summary; the first lines are printed.
- **Steps:** the bill's chunk file was copied to a scratch folder; `summarize_all_bills(<scratch>/chunks, <scratch>/out, rate_delay=4.0)` was run with `LLM_BACKEND=ollama`.
- **Caveat:** the full 16-bill summarization job was sharing Ollama at the same time, so per-section time is slower than idle.
- **Display note:** tqdm redraws its progress bar using carriage returns. Only the final state of each line was kept, which is what a terminal shows.
- **Caption:** *Fig. X. Hierarchical summarization stage running on the local LLM (section summaries, then bill summary).*

### 19_terminal_latency_groq_vs_local.png  (text: `terminal_logs/T7_latency_groq_vs_local.txt`; script: `terminal_logs/latency_compare.py`)
- **Shows:** the same 3 questions with the same retrieved context and the same `RAG_PROMPT`, sent to:
  - Groq `qwen/qwen3.8-27b`: first word 0.40–0.78 s, total 1.11–2.59 s, average **1.67 s**;
  - local `qwen3:8b`: first word 26.9–46.7 s, total 57.7–82.8 s, average **69.20 s**; Ollama compute-only average **30.47 s**; **13.5 tokens/s**.
- **Proves:** speed trade-off between the cloud API and the local model.
- **Caveat:** the local model was shared with the running 16-bill summarization job.
- **Steps:** run `python3 latency_compare.py` from a project copy using local Chroma.
- **Caption:** *Fig. X. Answer latency for identical queries: Groq cloud API vs local qwen3:8b.*

### 20_terminal_latency_groq_vs_local_idle.png  (text: `terminal_logs/T8_latency_groq_vs_local_idle.txt`; script: `terminal_logs/latency_compare.py`)
- **Shows:** the same test as screenshot 19, re-run after the summarization job finished, with the local model idle:
  - Groq `qwen/qwen3.8-27b`: first word 0.64–1.23 s, total 1.37–2.81 s, average **2.08 s**;
  - local `qwen3:8b`: first word 6.0–14.8 s, total 15.6–45.4 s, average **30.05 s**; Ollama compute-only average **28.71 s**; **18.9 tokens/s**.
- **Proves:** a fair speed comparison of the cloud API and the local model; Groq is about 14× faster for live Q&A.
- **Steps:** after all other Ollama jobs have stopped, run `python3 latency_compare.py` from a project copy using local Chroma.
- **Caption:** *Fig. X. Answer latency for identical queries with the local model idle: Groq cloud API vs local qwen3:8b.*
