# PROJECT_CONTEXT.md — BillSense

> **RULE FOR WHOEVER WRITES THE IEEE REPORT: do not put file names, file paths, folder names, script names or commit hashes in the report.**
> They appear in this file only so facts can be checked.
> In the report, describe things by what they do. Examples:
> - "the chunking module", not `src/chunking.py`;
> - "the backend API", not `backend/api.py`;
> - "the extracted text of the bill", not `data/extracted/…`.
>
> Screenshots are referred to as "Fig. N", never by file name.
> Function names, environment variables and config keys (e.g. `merge_small_chunks`, `LLM_BACKEND`) should also be described in plain words, unless a short code listing is truly needed.

> Purpose: fact sheet for writing the IEEE report. Every claim cites the file it came from.
> Tags: **[MISSING: …]** = the student must supply this. **[INFERRED]** = my reading of the code, not stated anywhere.
> **[COMPUTED]** = a number I calculated directly from the data files in the repo (method given).
> Snapshot taken: 2026-12-03, branch `main` at commit `05ed84c` (`git log`).
> Screenshots and raw terminal outputs from the real running project: `report_assets/screenshots/` (see `INDEX.md` there) and `report_assets/terminal_logs/`.

**Important note on two "plan vs. built" sources.**
- `document.md` is the **original project plan**. It proposes Google Gemini 1.5 Pro, Gemini embeddings, Chroma and a Streamlit UI (`document.md`, "Tech Stack (All Free)").
- The **actual code** uses Groq / local Ollama LLMs, sentence-transformers embeddings, Qdrant Cloud (with Chroma fallback), FastAPI and Next.js (`src/llm.py`, `src/embed.py`, `src/db.py`, `backend/api.py`, `frontend/package.json`).
- Use `document.md` only for problem/motivation/plan. Use the code for everything that was built.

---

## 1. Project title and one-line summary

- **Title:** BillSense — RAG-based Indian Bill Summarization & Q&A System (`HANDOVER.md` line 4; `README.md` line 1 uses "BillSense — RAG-based Indian Bill Q&A System").
- **One line:** A Retrieval-Augmented Generation (RAG) system that takes long Indian government bills, produces plain-language hierarchical summaries, and answers natural-language questions with grounded citations (`README.md`, intro paragraph).
- **Repository:** https://github.com/JaiprakashSahu/BillSense (`HANDOVER.md`, header).
- **Formal report title:** [MISSING: exact title to use on the IEEE report, if different]

## 2. Problem statement

- Indian government bills are long. The README says 200–300+ pages (`README.md`). The handover guide says 10–600+ pages (`HANDOVER.md`, "What is BillSense?").
- The largest bill in the dataset has 624 pages (Income Tax Bill 2025) (`data/extracted/Income_Tax_Bill_2025_meta.json`; see Section 10).
- Who faces it: "citizens/journalists rarely read full bills" (`document.md`, "Why This Project Works", point 1).
- "millions of Indians affected by bills they never read" (`document.md`, "What to Emphasize in Your Project Defense", point 1).
- [MISSING: any formal problem statement your guide approved, or any survey/statistic you want to cite on how few people read bills]

## 3. Motivation and objectives

**Motivation** (all from `document.md`):
- Real-world value: citizens and journalists rarely read full bills ("Why This Project Works").
- Inspired by "MiAI Law's legal case pipeline (30-40K pages → 20-25 page summaries + RAG Q&A)", applied to a different domain (Indian legislation) ("Project Overview").
- Constraint: zero budget, free tiers only ("Project Overview").
- Target: academic project deliverable + portfolio piece ("Project Overview").

**Objectives** [INFERRED from `README.md` "What it does" and the pipeline stages in `run_pipeline.py`]:
1. Extract text from bill PDFs.
2. Split bills into section-aware chunks that follow legal structure.
3. Generate plain-language section summaries and a bill-level summary.
4. Let users ask questions and get answers that cite sections of the bill.
5. Keep cost at zero (free tiers, local models).
6. (Added Dec 2026) Allow summarization with a local LLM, without any cloud API (`src/llm.py`, commit `05ed84c`).

- [MISSING: official objectives list from your synopsis, if one was submitted]

## 4. Existing solutions and their gaps

- The only existing system named in the repo is **MiAI Law** (`document.md`, "Comparison to MiAI Law").
- Comparison table from `document.md`:

| Aspect | MiAI Law | BillSense (as planned in document.md) |
|---|---|---|
| Domain | US legal cases | Indian bills |
| Scale | 3M+ documents | 3–10 documents |
| LLM | GPT-4 (paid) | Gemini (free) — *actual build uses Groq/Ollama* |
| Vector DB | Milvus | Chroma — *actual build uses Qdrant Cloud + Chroma fallback* |
| Interface | Copilot plugin | Streamlit — *actual build uses Next.js* |
| Summarization | Hierarchical (chunks → merge) | Same pattern |
| Cost | Enterprise-level | Free tier |

- Data sources named, which are human-written explainers, not automated Q&A: PRS Legislative Research (prsindia.org), Sansad (sansad.in), India Code (indiacode.nic.in) (`document.md`, "Data Sources").
- [MISSING: literature survey — related papers or tools (e.g. other legal summarization/RAG systems) and their gaps. Nothing about this is in the repo.]

## 5. Proposed solution

What was built (from code):
- A 4-stage offline pipeline: **Extract → Chunk → Embed → Summarize** (`run_pipeline.py`, module docstring).
- A **FastAPI** backend serving bill lists, summaries, and RAG Q&A (normal and streaming) (`backend/api.py`).
- A **Next.js** web UI with a year-wise bill sidebar, an "Ask" tab and a "Bill Summary" tab (`frontend/src/app/page.tsx`).

How it differs (as stated or visible in the repo):
- **Section-aware chunking** instead of fixed-size chunks. "Legal text has meaningful structure — respect it" (`document.md`, "Key Design Decisions" 1). Implemented with regex in `src/chunking.py`.
- **Hierarchical summarization** (section summaries → bill summary), which "preserves granularity for citation" (`document.md`, "Key Design Decisions" 2). Implemented in `src/summarize.py`.
- **Cited answers**: the prompt asks the LLM to cite `[Section X]` or `[Clause X]` (`src/generate.py`, `RAG_PROMPT`).
- **Zero cost**: local embeddings (`src/embed.py`), free Groq tier or a local LLM (`src/llm.py`), free Qdrant tier (`HANDOVER.md`, tech stack).
- **Pluggable LLM backend**: one setting switches between the Groq cloud API and a local Ollama model (`src/llm.py`, `LLM_BACKEND`).
- **Indian-legislation focus**: 17 Indian bills, 2019–2026 (`data/raw_pdfs/`). The 17th, the Delimitation (Second) Bill 2026, was added on 2026-12-03.

## 6. System architecture

**Components** (`HANDOVER.md`, "Architecture"; code files listed):

| # | Component | File(s) |
|---|---|---|
| 1 | PDF text extraction (PyMuPDF) | `src/ingestion.py` |
| 2 | Section-aware chunking | `src/chunking.py` |
| 3 | Embedding (all-MiniLM-L6-v2) + vector store | `src/embed.py`, `src/db.py` |
| 4 | Hierarchical summarization | `src/summarize.py` |
| 5 | LLM client (Groq or Ollama) | `src/llm.py` |
| 6 | Retrieval | `src/retrieve.py` |
| 7 | Answer generation | `src/generate.py`, `backend/api.py` (`/api/stream`) |
| 8 | REST + SSE backend | `backend/api.py` |
| 9 | Web frontend | `frontend/src/app/page.tsx`, `frontend/src/components/rag/*`, `frontend/src/hooks/useRAGStream.ts` |
| 10 | Pipeline runner / commands | `run_pipeline.py`, `Makefile`, `setup.sh` |

**Offline data flow** (`run_pipeline.py`):
1. PDF in `data/raw_pdfs/` → PyMuPDF → `data/extracted/<bill>.txt` + `<bill>_meta.json`.
2. Text → regex section split → drop filler → merge small → split oversized → `data/chunks/<bill>_chunks.json`.
3. Chunks → 384-dim embeddings → Qdrant Cloud collection `bill_<bill>` (or local Chroma if `QDRANT_URL` is empty) (`src/db.py`, `src/embed.py`; dimension from `HANDOVER.md` Stage 3).
4. Chunks → LLM section summaries → `<bill>_sections.json` → condensed → LLM bill summary → `<bill>.md` in `data/summaries/` (Groq) or `data/summaries_local/<model>/` (Ollama) (`src/summarize.py`, `run_pipeline.py`).

**Online (query) flow** (`backend/api.py` `/api/stream`, `frontend/src/hooks/useRAGStream.ts`):
1. User picks a bill and types a question in the Next.js UI.
2. Frontend POSTs `{query, bill_id, top_k}` to `/api/stream`.
3. Backend embeds the query with the same model and fetches the top-k chunks from the bill's collection.
4. Backend builds a prompt from those chunks (each cut to 1000 chars, context capped at 4000 words) and streams the LLM answer as Server-Sent Events.
5. Frontend shows a status line, the streamed answer (Markdown) and a Sources table.

- An ASCII architecture diagram exists in `README.md` ("Architecture") and `document.md` ("System Architecture"). The `document.md` diagram shows the *planned* stack (Gemini/Streamlit).
- [MISSING: a proper architecture figure (PNG/SVG) for the report — none exists in the repo]

## 7. Tech stack (versions)

Versions from `frontend/package.json`, installed packages (`pip list` on the dev machine) and `frontend/node_modules`. `requirements.txt` has **no version pins**.

| Layer | Tool | Version | Source |
|---|---|---|---|
| Language | Python | 3.9.6 (dev machine); `HANDOVER.md` says "3.9+" | `/usr/bin/python3 --version`, `HANDOVER.md` |
| Language | TypeScript | 5.9.3 (installed; `^5` in package.json) | `frontend/package.json` |
| Runtime | Node.js | v26.5.0 (dev machine); `HANDOVER.md` says "18+" | `node --version`, `HANDOVER.md` |
| LLM (cloud) | Groq API, model `qwen/qwen3.8-27b`; Python SDK `groq` 1.0.0 | — | `src/llm.py` (`GROQ_MODEL`) |
| LLM (local) | Ollama 0.40.19, model `qwen3:8b` (default) | — | `src/llm.py` (`OLLAMA_MODEL`), `ollama --version` |
| HTTP client (Ollama) | httpx | 0.28.1 | `requirements.txt`, `src/llm.py` |
| Embeddings | sentence-transformers, model `all-MiniLM-L6-v2` | 5.1.2 (torch 2.8.0, transformers 4.57.6) | `src/embed.py` |
| Vector DB (primary) | Qdrant Cloud, `qdrant-client` | 1.16.1 | `src/db.py`, commit `cd8eb9a` |
| Vector DB (fallback) | Chroma (`chromadb`, PersistentClient) | 1.5.9 | `src/db.py` |
| PDF parsing | PyMuPDF (`fitz`) | 1.26.5 | `src/ingestion.py` |
| Backend | FastAPI + Uvicorn + Pydantic | 0.128.8 / 0.39.0 / 2.13.5 | `backend/api.py` |
| Config | python-dotenv | 1.2.1 | `src/llm.py`, `src/db.py` |
| Progress bars | tqdm | 4.70.0 | `src/summarize.py`, `src/embed.py` |
| Frontend | Next.js | 16.3.8 | `frontend/package.json` (note: `HANDOVER.md` says "Next.js 15" — outdated) |
| Frontend | React / React-DOM | 19.2.8 | `frontend/package.json` |
| Styling | Tailwind CSS (v4, via `@tailwindcss/postcss`) | 4.3.3 | `frontend/package.json` |
| Markdown render | marked | 18.0.14 | `frontend/src/components/rag/AnswerSection.tsx`, `SummarySection.tsx` |
| Fonts | Geist, Geist Mono (`next/font/google`) | — | `frontend/src/app/layout.tsx` |
| Legacy UI | Streamlit | 1.50.0 installed; **not** in `requirements.txt` | `app/streamlit_app.py` |
| Deploy config (unused [INFERRED]) | Docker `python:3.11-slim` + Chroma server, Render.com free plan, 1 GB disk | — | `chroma-server/Dockerfile`, `chroma-server/render.yaml` |
| Tools | Make (GNU Make 3.81), Git, GitHub CLI | — | `Makefile`, `targets.log`, `HANDOVER.md` |
| Dev OS | macOS 27.2.1, Apple M4, 16 GB RAM | — | `sw_vers`, `sysctl` on dev machine |

- `tiktoken` is listed in `requirements.txt` but not imported anywhere in the code [INFERRED: unused].
- `highlight.js` is in `frontend/package.json` but not imported in `frontend/src` [INFERRED: unused].

## 8. Modules and features

### 8.1 Ingestion — `src/ingestion.py`
- Purpose: PDF → text.
- How: opens each PDF with `fitz.open`, calls `page.get_text()` per page, joins pages with `=== PAGE n ===` markers.
- Output: `<bill>.txt` and `<bill>_meta.json` (`file_name`, `total_pages`, `total_chars`, `pages_summary` with chars per page).

### 8.2 Chunking — `src/chunking.py`
- Purpose: split bill text into legal sections.
- Regex section headers: `CHAPTER/Chapter <roman|digit>`, `<n>. <Capital letter>`, `SECTION/Section <n>`, `SCHEDULE`, `PART <roman|digit>` (`chunk_bill`).
- Steps per bill (`chunk_all_bills`):
  1. split at headers (pieces < 20 chars dropped);
  2. split oversized chunks (> 3000 words) at paragraph breaks (`split_oversized_chunk`, `max_words=3000`), labelled "(Part n)";
  3. drop filler chunks: < 15 words, or < 30 chars left after removing page markers / "TABLE OF CONTENTS" / "ARRANGEMENT OF CLAUSES" / dashes / bare numbers (`is_filler_chunk`);
  4. merge consecutive chunks until each reaches ≥ 500 words (`merge_small_chunks`, `min_words=500`); merged headers are joined with " | ".
- Chunk fields: `chunk_id`, `section_header`, `content`, `bill_name`, `char_count`, `word_count` (`data/chunks/*.json`).
- Reason for merging: "to reduce API calls while keeping context" (`src/chunking.py`, docstring).

### 8.3 Embedding + vector store — `src/embed.py`, `src/db.py`
- Model: `SentenceTransformer('all-MiniLM-L6-v2')`, loaded once and reused.
- Only the first 5000 characters of each chunk are embedded (`texts = [chunk['content'][:5000] ...]`); batch size 32.
- Qdrant mode (if `QDRANT_URL` set): delete + recreate collection, cosine distance, vector size = embedding length, upload in batches of 100; payload holds content, chunk_id, section_header, bill_name, word_count.
- Chroma mode: `PersistentClient(path=CHROMA_PATH or ./chroma_db)`, collection metadata `hnsw:space = cosine`, ids `<bill>_chunk_<id>`.
- Collection name: `bill_` + bill name with spaces → `_`, commas/brackets removed, cut to 63 chars (`sanitize_collection_name`).
- Active mode on the dev machine: Qdrant (`QDRANT_URL` is set in `.env`).
- **Status on 2026-12-03 (morning):** the original Qdrant Cloud cluster (AWS São Paulo) was **unreachable**. The TLS connection was reset by the server, while other HTTPS sites worked. Q&A in the normal setup failed with `[Errno 54] Connection reset by peer`. The owner's Qdrant account later showed no clusters, so the cluster had been removed [INFERRED: free-tier cleanup after inactivity; last embedding was 2026-10-03].
- **Fix (2026-12-03):** a new free cluster was created (AWS Seoul, `ap-northeast-2`), `.env` updated, and `make embed` re-uploaded all **17 bills / 574 vectors** in 54 s. Vector counts per collection match the chunk files. The new URL is in `HANDOVER.md`.
- The local Chroma store `chroma_db/` also holds all **17 collections**. It is used automatically when `QDRANT_URL` is empty (`src/db.py`).
- Earlier: "All 16 bills (569 vectors) embedded to Qdrant Cloud" (commit `cd8eb9a` message).

### 8.4 LLM client — `src/llm.py`
- `LLM_BACKEND=groq` (default) or `ollama`, set in `.env`.
- **Groq:** `GroqRotatingClient` loads `GROQ_API_KEY`, `GROQ_API_KEY_2` … `_19`. On HTTP 429 / "rate_limit" it switches to the next key. If all keys are exhausted it waits 120 s × (retry+1), up to 3 retries.
- **Ollama:** `OllamaClient` calls the native `/api/chat`:
  - Context window: `num_ctx` defaults to 16384 (`OLLAMA_NUM_CTX`).
  - `num_predict` is set from `max_tokens`.
  - `think: false` disables reasoning output; it is retried without the flag if the server rejects it.
  - Read timeout: 900 s.
  - On startup it checks that the server is reachable and the model is downloaded.
- Both clients return the same response shape (`choices[0].message.content` / `choices[0].delta.content`), so callers are unchanged.
- `<think>…</think>` blocks are stripped from replies, including from streamed tokens (`strip_thinking`, `_ThinkFilter`).

### 8.5 Summarization — `src/summarize.py`
- **Section level:**
  - Each chunk (first 6000 chars) goes through `SECTION_PROMPT`, with `max_tokens=1024`.
  - The prompt asks for: purpose, obligations/rights, penalties/exceptions, preserved section numbers, and 3–8 Markdown bullet points.
- **Bill level** (`summarize_bill`):
  - If the joined section summaries exceed the word limit (3000 for Groq, 6000 for local), they are condensed in batches of 3 with `CONDENSE_PROMPT` (`max_tokens=512`).
  - Further passes condense batches of 5 (`max_tokens=256`) until under the limit, for at most 5 passes; after that the text is cut to (limit − 500) words.
  - The final `BILL_PROMPT` (`max_tokens=4096`) asks for 6 parts: Executive Summary, Key Provisions, Rights & Obligations, Penalties & Enforcement, Notable Exceptions or Limitations, Key Definitions.
- **Concurrency:** `ThreadPoolExecutor`, 5 workers for Groq and 1 for local. Groq calls are staggered by `rate_delay` (4.0 s from `run_pipeline.py`); there are no sleeps in local mode.
- **Resumable:** progress is saved to `<bill>_sections.json` after each batch, and bills that already have a `.md` file are skipped.
- **Error handling:** a failed chunk is retried once; if the bill-level call fails, it waits 30 s and retries once.
- `BATCH_PROMPT` is defined but never called [INFERRED: unused].
- The multi-pass condensing was added for the Income Tax Bill (256 chunks) (commit `9637ba6`).

### 8.6 Retrieval + generation — `src/retrieve.py`, `src/generate.py`, `backend/api.py`
- Retrieval: embed the query, then search the bill's collection for the top-k results (default 5).
  - Qdrant returns similarity, converted to `distance = 1 − score`.
  - Chroma returns cosine distance directly.
- Generation:
  - Context = top-k chunks, each cut to 1000 chars and labelled `[Section: <header>]`. If it exceeds 4000 words it is cut to the first 4000 words ("stay under Groq's 7K input token limit", commit `1343c18`).
  - `max_tokens=2048`.
- Prompt policy (commit `1343c18`, "no refusals"):
  - If the exact answer is not in the context, the model should "use what IS available to give the most relevant and helpful response".
  - The original plan instead said to answer "ONLY" from context and refuse otherwise (`document.md`, Phase 5 `RAG_PROMPT`).
- The same commit raised `top_k` from 3 to 5 and the per-chunk context from 800 to 1000 chars.

### 8.7 Backend API — `backend/api.py`
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | `{"status":"ok","service":"BillSense"}` |
| GET | `/api/bills` | List bills (found by scanning `data/chunks/*_chunks.json`), each with `id`, `name`, `year` (first 4-digit number in the name), `has_summary`; plus the same bills grouped by year, newest first |
| GET | `/api/bills/{bill_id}/summary` | Returns the `.md` summary; 404 if missing |
| POST | `/api/query` | Body `{query, bill_id, top_k=5}` → `{answer, sources[], processing_time}` |
| POST | `/api/stream` | Same input. SSE events: `progress` (searching / generating), `chunk` (answer tokens), `complete` (sources + processing_time), `error` |

- CORS allows all origins. The server runs on `0.0.0.0:8000` via uvicorn.
- `SUMMARIES_DIR` in `.env` chooses which summary folder is served.

### 8.8 Frontend — `frontend/`
- `page.tsx`:
  - Collapsible sidebar with bills grouped by year.
  - "Ask" and "Bill Summary" tabs.
  - Q&A results are cached per bill, so switching bills keeps old answers.
  - If the API is down, it falls back to 3 hard-coded bills.
- Example questions: `getExampleQueries` shows 6 ready-made questions per bill topic (data protection, criminal law, tax, telecom, competition, waqf, farm, banking/insurance, energy, aviation, tribunals, delimitation, mining), with a generic fallback.
- `QueryForm.tsx`: question box plus a top-k selector with options 2, 3 and 5. The **UI default is 3** (`useState(3)`), while the API default is 5 (`QueryRequest.top_k = 5` in `backend/api.py`).
- `useRAGStream.ts`: reads the SSE stream and tracks the stages connecting → searching → generating → writing → complete/error.
- `AnswerSection.tsx` / `SummarySection.tsx`: render Markdown with `marked`.
- `SourcesSection.tsx`: table of the retrieved sections with a colour-coded relevance badge (green < 0.5 distance, yellow < 0.8, grey otherwise).
- `next.config.ts`: rewrites `/api/*` to `NEXT_PUBLIC_API_URL`, default `http://localhost:8000`.
- Page title: "BillSense — Indian Bill Q&A" (`layout.tsx`).

### 8.9 Legacy Streamlit app — `app/streamlit_app.py`
- A Summary + Q&A UI built with Streamlit, following the `document.md` Phase 6 plan, with 3 hard-coded bills.
- It is not used by the `Makefile` [INFERRED: superseded by Next.js]. See Limitations for why it would not run correctly.

### 8.10 Tooling
- `Makefile` targets: help, setup, pipeline, extract, chunk, embed, summarize, serve, frontend, dev, stop, clean. `PYTHON` can be overridden.
- `setup.sh`: checks Python/Node, installs dependencies, copies `.env.example`.
- `HANDOVER.md`: onboarding guide for the second developer.

## 9. Algorithms, models and methods

| Item | Exact name / value | Source |
|---|---|---|
| Overall method | Retrieval-Augmented Generation (RAG) + hierarchical (map-reduce style [INFERRED term]) summarization | `README.md`, `src/summarize.py` |
| Cloud LLM | `qwen/qwen3.8-27b` on Groq | `src/llm.py` |
| Local LLM | `qwen3:8b` on Ollama (default; `llama3.1:8b` suggested as second model) | `src/llm.py`, `README.md` |
| Local LLM params | `num_ctx=16384`, `think=false`, `num_predict=max_tokens` | `src/llm.py` |
| Embedding model | `all-MiniLM-L6-v2`, 384 dimensions | `src/embed.py`, `HANDOVER.md` |
| Similarity | Cosine (Qdrant `Distance.COSINE`; Chroma `hnsw:space=cosine`) | `src/embed.py` |
| Index | HNSW (Chroma metadata key) | `src/embed.py` |
| Retrieval | top-k nearest neighbours; API default k = 5, UI default k = 3 (UI options 2, 3, 5) | `src/retrieve.py`, `backend/api.py`, `QueryForm.tsx` |
| Local LLM model facts | 8.2B parameters, Q4_K_M quantization, model defaults temperature 0.6 / top_p 0.95 / top_k 20, runs 100% on GPU (Apple Metal), 7.4 GB in memory at 16384 context | `report_assets/terminal_logs/T4_local_llm_ollama.txt` |
| Chunking | Regex section split; filler filter (<15 words / <30 clean chars); merge to ≥500 words; split >3000 words at paragraphs | `src/chunking.py` |
| Embedding input cap | first 5000 chars of chunk | `src/embed.py` |
| Section summary | input first 6000 chars; `max_tokens=1024`; 3–8 bullets | `src/summarize.py` |
| Condensing | batches of 3 (512 tok), then batches of 5 (256 tok), ≤5 passes; limit 3000 words (Groq) / 6000 (local) | `src/summarize.py` |
| Bill summary | `max_tokens=4096`; 6 fixed headings | `src/summarize.py` |
| RAG context | top-k chunks × 1000 chars, ≤4000 words; answer `max_tokens=2048` | `src/generate.py`, `backend/api.py` |
| Rate limiting (Groq) | 5 workers, 4.0 s stagger, key rotation on 429, back-off 120 s × n | `src/summarize.py`, `run_pipeline.py`, `src/llm.py` |
| Groq free-tier limits (as documented) | 200K tokens/day, 7K input tokens/min, 30 requests/min per key | `HANDOVER.md`, "API Key Rotation" |
| Prompting | Zero-shot role prompts ("You are a legal analyst specializing in Indian legislation") [INFERRED: zero-shot — no examples in prompts] | `src/summarize.py`, `src/generate.py` |
| Decoding | Code sets no temperature / top-p → provider defaults. For local qwen3:8b these are temperature 0.6, top_p 0.95, top_k 20 (`ollama show`); Groq's server defaults are not recorded in the repo | `src/llm.py`, `report_assets/terminal_logs/T4_local_llm_ollama.txt` |

## 10. Dataset / inputs

- **Source:** PRS India Bill Track, https://prsindia.org/billtrack ("CC 4.0 license, free") (`HANDOVER.md`, "How to Add New Bills"). Other sources listed in the plan: sansad.in, indiacode.nic.in (`document.md`).
- **Format:** PDF, named `Bill_Name_Year.pdf` (`HANDOVER.md`), stored in `data/raw_pdfs/` (16 files tracked in git, commit `d9c1efb`).
- **Size:** 16 bills, 2019–2026; 1,219 pages; 3,544,323 extracted characters; 569 chunks; 558,783 words after chunking [COMPUTED: summed from `data/extracted/*_meta.json` and `data/chunks/*_chunks.json`].
- `HANDOVER.md` now states "17 bills, 574 vectors across 8 years (2019–2026)".
- **Added on 2026-12-03:** Delimitation (Second) Bill 2026 (Bill No. 159 of 2026, as introduced in Lok Sabha; official text from PRS India). It is the revised version of the Delimitation Bill 2026 (Bill No. 108), and adds a 50% seat increase to give effect to women's reservation (its Section 10). The table and the 16-bill totals below are the original dataset; with the new bill the totals are **17 bills, 1,229 pages, 3,570,595 characters, 574 chunks** [COMPUTED].

Per-bill table [COMPUTED from `data/raw_pdfs`, `data/extracted/*_meta.json`, `data/chunks/*.json`, `data/summaries/*.md`]:

| Bill | PDF MB | Pages | Extracted chars | Chunks | Avg words/chunk | Min–max words | Final summary words (Groq) |
|---|---|---|---|---|---|---|---|
| Banking Regulation Amendment Bill 2020 | 0.09 | 16 | 35,530 | 7 | 860 | 510–1374 | 1,345 |
| Bharatiya Nyaya Sanhita 2023 | 0.51 | 145 | 489,695 | 90 | 918 | 501–3280 | 1,560 |
| Bharatiya Vayuyan Vidheyak 2024 | 0.33 | 26 | 77,893 | 12 | 946 | 89–1942 | 1,196 |
| Competition Amendment Bill 2022 | 0.27 | 41 | 119,846 | 25 | 793 | 502–1347 | 1,338 |
| Delimitation Bill 2026 | 0.25 | 10 | 24,073 | 4 | 904 | 192–1782 | 1,102 |
| Delimitation (Second) Bill 2026 *(added 2026-12-03)* | 0.27 | 10 | 26,272 | 5 | 795 | 466–1165 | 1,141 |
| Digital Personal Data Protection Bill 2023 | 0.63 | 33 | 82,551 | 13 | 1033 | 549–2264 | 1,246 |
| Energy Conservation Amendment Bill 2022 | 0.10 | 15 | 33,630 | 9 | 609 | 526–705 | 1,418 |
| Farmers' Produce Trade and Commerce Bill 2020 | 0.08 | 13 | 27,851 | 7 | 620 | 254–1030 | 1,217 |
| General Insurance Business Amendment Bill 2021 | 0.07 | 6 | 9,737 | 3 | 516 | 381–603 | 1,068 |
| Income Tax Bill 2025 | 9.11 | 624 | 1,833,059 | 256 | 1105 | 118–3431 | 1,156 |
| Insurance Laws Amendment Bill 2025 | 0.84 | 66 | 197,705 | 32 | 964 | 500–2771 | 1,003 |
| MMDR Amendment Bill 2026 | 0.72 | 9 | 10,933 | 3 | 541 | 460–640 | 1,111 |
| Personal Data Protection Bill 2019 | 0.29 | 57 | 157,923 | 25 | 996 | 46–2832 | 1,618 |
| Telecommunications Bill 2023 | 0.13 | 46 | 118,605 | 22 | 807 | 209–1435 | 1,479 |
| Tribunals Reforms Bill 2021 | 0.45 | 72 | 219,572 | 41 | 853 | 54–2723 | 1,186 |
| Waqf Amendment Bill 2024 | 0.77 | 40 | 105,720 | 20 | 863 | 40–2212 | 1,246 |
| **Total (original 16)** | — | **1,219** | **3,544,323** | **569** | — | — | **20,289** |
| **Total (17 bills)** | — | **1,229** | **3,570,595** | **574** | — | — | **21,430** |

- **Preprocessing:** PyMuPDF text extraction with page markers → regex section split → filler removal → merge/split (Section 8.2).
- History: started with 3 bills (`document.md` "Recommended starting set"; `README.md` "Sample Bills"); 13 more added for 2020–2026 (commit `ad9c2db`).
- [MISSING: how the 16 bills were chosen (criteria), and the date they were downloaded]

## 11. Implementation details

- **Configuration (`.env`, template in `.env.example`):** `LLM_BACKEND`, `LLM_MODEL`, `OLLAMA_URL`, `OLLAMA_NUM_CTX`, `SUMMARIES_DIR`, `GROQ_API_KEY[_2.._19]`, `QDRANT_URL`, `QDRANT_API_KEY`, `CHROMA_PATH` (`src/db.py`), `NEXT_PUBLIC_API_URL` (frontend).
- **Storage "schema":** there is no relational database. Data is stored as files plus vector collections.
  - Chunk JSON: `{chunk_id, section_header, content, bill_name, char_count, word_count}` (`data/chunks/*.json`).
  - Section summary JSON: `{chunk_id, section_header, summary}` (`data/summaries/*_sections.json`).
  - Bill summary: Markdown `# Summary: <Bill Name>` + six sections (`data/summaries/*.md`).
  - Extraction meta: `{file_name, total_pages, total_chars, pages_summary[{page, chars}]}` (`data/extracted/*_meta.json`).
  - Vector collection per bill: `bill_<name>`; Qdrant point = `{id, vector[384], payload{content, chunk_id, section_header, bill_name, word_count}}` (`src/embed.py`).
- **API contract:** see Section 8.7. Streaming uses SSE `data: {json}\n\n` lines (`backend/api.py`, `useRAGStream.ts`).
- **Prompts:** `SECTION_PROMPT`, `CONDENSE_PROMPT`, `BILL_PROMPT` (`src/summarize.py`); `RAG_PROMPT` (`src/generate.py`, duplicated inline in `backend/api.py`).
- **Version history (13 commits, 2026-10-03 → 2026-12-03)** (`git log`):

| Date | Commit | What changed |
|---|---|---|
| 2026-10-03 | `2194d22` | Initial project setup |
| 2026-10-03 | `fc43b8a` | Full pipeline, FastAPI backend, Next.js frontend |
| 2026-10-03 | `0e70c51` | API key rotation, optimized chunking, batch summarization |
| 2026-10-03 | `ad9c2db` | Shared Chroma support, sidebar UI, 13 new bills |
| 2026-10-03 | `cd8eb9a` | Switch to Qdrant Cloud |
| 2026-10-03 | `f930c8d` | Handover guide, dev branches |
| 2026-10-04 | `9637ba6` | Multi-pass condensing for large bills |
| 2026-10-04 | `1343c18` | RAG Q&A improvements (top_k 5, no refusals) |
| 2026-10-04 | `d9c1efb` | All data files committed |
| 2026-12-03 | `05ed84c` | Local LLM (Ollama) backend |

## 12. Setup and how to run

From `README.md`, `HANDOVER.md`, `Makefile`, `setup.sh`:

1. Clone the repo:
   ```bash
   git clone https://github.com/JaiprakashSahu/BillSense.git
   ```
2. Install dependencies: run `./setup.sh` or `make setup`. This means `pip install -r requirements.txt` plus `npm install` in `frontend/`.
3. Create `.env` from `.env.example`. Add a Groq key, or set `LLM_BACKEND=ollama`. Add Qdrant URL and key, or leave them empty to use local Chroma.
4. Optional local LLM:
   ```bash
   brew install ollama
   ollama serve
   ollama pull qwen3:8b
   ```
5. Put PDFs in `data/raw_pdfs/`, then run `make pipeline`. Single stages: `make extract`, `make chunk`, `make embed`, `make summarize`.
6. Start the app with `make dev`. Backend: http://localhost:8000; frontend: http://localhost:3000.
7. Stop with `make stop`.

- On the dev machine, the system Python must be used: `make … PYTHON=/usr/bin/python3`. The Homebrew Python 3.15 on that machine lacks the packages (`Makefile` `PYTHON` variable).

## 13. Testing done

- `tests/` contains only `.gitkeep`. **There are no automated tests** (`tests/`).
- No test cases, evaluation scripts or evaluation result files are in the repo.
- Manual checks documented: `HANDOVER.md` "Step 5: Verify setup" (Groq "Hi" call, Qdrant collection count).
- The plan described an evaluation that was **not found** in the repo (`document.md`, Phase 7):
  - 20–30 questions per bill;
  - citation accuracy, recall@5, faithfulness;
  - 5-point Likert user rating on 10 queries.
- Local-LLM client: tested on 2026-12-02 against a mock Ollama server (normal and streaming replies, think-tag stripping, error messages) and with one real `qwen3:8b` call. This was done in a Claude Code session; it is not saved in the repo.

**System checks run on 2026-12-03 while capturing screenshots** (evidence in `report_assets/`):

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | API health, bill list, summary, unknown bill | All endpoints answer; unknown bill → HTTP 404 "Summary not found for this bill" | `terminal_logs/T1_api_endpoints.txt`, screenshot 13 |
| 2 | Pipeline stages 1–2 reproducibility | Re-running extraction + chunking on all 16 PDFs gave chunk files **byte-identical** to the committed `data/chunks/*.json` (`cmp`) | `terminal_logs/T2_pipeline_extract_and_chunk.txt`, screenshot 14 |
| 3 | Retrieval | Top-5 retrieval works for DPDP and BNS queries; repeated runs gave identical distances | `terminal_logs/T3_retrieval_top5.txt`, screenshot 15 |
| 4 | End-to-end Q&A in the UI (3 queries) | All 3 completed with streamed answers + sources | screenshots 04–07, 10, 11 |
| 5 | Out-of-scope question | Model says the bill does not cover it, but also adds outside knowledge (IPC s.302) | screenshot 11 |
| 6 | Backend unreachable (request blocked in browser) | UI shows "Error: Failed to fetch", no crash | screenshot 12 |
| 7 | Manual accuracy spot check of 2 answers against bill text | See below | `data/extracted/*.txt`, screenshots 05, 10 |

**Manual spot check** (only 2 answers; not a metric):
- **BNS, "What is the punishment for murder?"**
  - The Section 103(1) and 103(2) statements match the bill text (`data/extracted/Bharatiya_Nyaya_Sanhita_2023.txt`, lines ~3200–3204).
  - The bullet citing Section 110 has the correct penalty figures but labels it "culpable homicide not amounting to murder". In the text, Section 110 is an act done with intent/knowledge that would be that offence if death were caused (an attempt); the offence itself is Section 105.
- **DPDP, "What are the penalties for data breaches?"**
  - Several amounts/citations do **not** match the Schedule (`data/extracted/Digital_Personal_Data_Protection_Bill_2023.txt`, lines ~1318–1380).
  - Example: the Schedule gives "May extend to ten thousand rupees" for breach of Data Principal duties (section 15), but the answer says 200 crore.
  - Likely cause: PyMuPDF extracted the table's offence column and penalty column as separate lists, so rows no longer line up [INFERRED from the extracted text layout].

- [MISSING: any manual testing you did — e.g. questions you asked, bills you checked, whether answers cited the right sections]
- [MISSING: did you run the Phase 7 evaluation anywhere (spreadsheet/notes)? If yes, provide the results]

## 14. Results and metrics

Only real numbers from repo outputs. **No accuracy, recall, faithfulness, ROUGE or latency results exist in the repo.**

**Pipeline outputs:**

| Item | Value | Source |
|---|---|---|
| Bills processed end-to-end (Groq) | 16/16 have a final `.md` summary | `data/summaries/` |
| Section summaries generated (Groq) | 569 | `data/summaries/*_sections.json` [COMPUTED] |
| Vectors in Qdrant | 574 (17 bills, new cluster, 2026-12-03) | `make embed` run; `HANDOVER.md` |

**Compression** [COMPUTED: word counts of `data/chunks` vs `data/summaries`]:
- Input chunk words: 558,783.
- Section-summary words: 163,778, about 3.4 : 1.
- Final bill-summary words: 20,289, about **28 : 1** overall.
- Final summaries range from 1,003 to 1,618 words per bill.
- Income Tax Bill 2025: 624 pages → 1,156-word summary.

**Chunking:**
- 569 chunks; average 516–1,105 words per chunk depending on the bill [COMPUTED].
- Chunks under 500 words remain in a few bills because the last chunk of a bill has nothing left to merge with [INFERRED from `merge_small_chunks`].

**Local LLM run (qwen3:8b, Apple M4 16 GB), finished on 2026-12-03:**
- **All 16 bills and all 569 sections summarized.** No section was skipped: the section count per bill equals its chunk count (e.g. Income Tax Bill 2025: 256 of 256).
- Started about 23:58 on 2026-12-02; the last bill summary was written at 11:05 on 2026-12-03, about **11 h 8 min wall-clock** (file times).
- This wall-clock time **includes periods when the Mac was asleep** (the macOS power log shows lid-close sleep from 07:28 onward) and periods when the screenshot and latency tests shared the model. So it is an upper bound, not pure compute time.
- Early, undisturbed pace: 70 sections in 43 min 44 s, about 37 s per section.
- Final local bill summaries: 617–1,108 words each, 14,634 words in total for 16 bills [COMPUTED].
- All 16 have the 6 required parts (Executive Summary, Key Provisions, Rights & Obligations, Penalties & Enforcement, Notable Exceptions or Limitations, Key Definitions). Most use bold labels instead of `###` headings; both render the same in the UI.
- No `<think>` text leaked into any output.
- Source: `data/summaries_local/qwen3-8b/`.

**Chunking funnel (real run, 2026-12-03)** (`report_assets/terminal_logs/T2_pipeline_extract_and_chunk.txt`):
- All 16 bills: **3,548 raw sections → 2,169 after filler removal → 569 merged chunks**.
- About 39% of raw pieces were filtered out [COMPUTED: (3548−2169)/3548].
- Stages 1–2 for all 16 PDFs (1,219 pages) took **6 s** wall time on the M4.
- Largest bill: Income Tax Bill 2025, 1,522 → 947 → 256.

**Retrieval (real run, local Chroma, all-MiniLM-L6-v2)** (`report_assets/terminal_logs/T3_retrieval_top5.txt`):

| Query (bill) | Top-1 similarity | Top-5 similarity range | Time |
|---|---|---|---|
| "What are the penalties for data breaches?" (DPDP 2023) | 0.4989 | 0.3872–0.4989 | 6.84 s (includes model load) |
| "What is the punishment for murder?" (BNS 2023) | 0.6056 | 0.4997–0.6056 | 0.17 s |

**End-to-end Q&A response time (real UI runs, 2026-12-03)** (app's own `processing_time`; screenshots 05, 10, 11):
- Setup: local qwen3:8b, local Chroma.
- **Caveat:** a full summarization job was sharing the same Ollama server, so these are upper-bound numbers, not idle-machine numbers.

| Bill | Question | top-k | Time |
|---|---|---|---|
| DPDP 2023 | What are the penalties for data breaches? | 5 | **92.05 s** |
| BNS 2023 | What is the punishment for murder? | 3 | **84.37 s** |
| Telecommunications 2023 | What is the punishment for murder? (out of scope) | 3 | **57.18 s** |

**Answer latency: Groq API vs local LLM, same prompt (real run, 2026-12-03)** (`report_assets/terminal_logs/T7_latency_groq_vs_local.txt`, script `latency_compare.py`, screenshot 19):
- Setup: same 3 questions, same retrieved chunks (local Chroma), same `RAG_PROMPT`, `max_tokens=2048`.
- Groq = `qwen/qwen3.8-27b` (cloud). Local = `qwen3:8b` (Ollama, Apple M4 16 GB).
- **Caveat:** the full 16-bill local summarization job was running on the same Ollama server, so local "total" includes waiting in the queue. "Compute-only" comes from Ollama's own timers (`prompt_eval_duration` + `eval_duration`).

| Question (bill, top-k) | Groq: first word | Groq: total | Local: first word | Local: total | Local: compute-only |
|---|---|---|---|---|---|
| Penalties for data breaches (DPDP, 5) | 0.78 s | 2.59 s | 26.86 s | 67.08 s | 40.30 s |
| Punishment for murder (BNS, 3) | 0.40 s | 1.11 s | 46.72 s | 82.83 s | 36.19 s |
| Punishment for murder (Telecom, 3) | 0.46 s | 1.30 s | 42.84 s | 57.70 s | 14.93 s |
| **Average** | — | **1.67 s** | — | **69.20 s** | **30.47 s** |

- Local generation speed: **13.5 tokens/s** average (13.1–14.3).
- Retrieval (embedding + vector search) adds about 1.3–1.8 s per query. The first query also took 11.04 s because the embedding model had to load.
- Ollama reported prompt processing of 0.08 s for 1,030–1,797 tokens. That is very fast, possibly because the same prompts had been run 15 min earlier in the UI [INFERRED: prompt cache]. So "compute-only" may slightly understate a first-time prompt.
- Groq was about **18× faster than local compute-only, and about 41× faster than local wall-clock** on average [COMPUTED: 30.47/1.67, 69.20/1.67].

**Answer latency re-run with the local model idle (real run, 2026-12-03, after the summarization job finished)** (`report_assets/terminal_logs/T8_latency_groq_vs_local_idle.txt`, screenshot 20):
- Same 3 questions, same retrieved chunks, same prompt, same settings as above. No other job on Ollama. The local model was cold-loaded for the first question.

| Question (bill, top-k) | Groq: first word | Groq: total | Local: first word | Local: total | Local: compute-only |
|---|---|---|---|---|---|
| Penalties for data breaches (DPDP, 5) | 1.23 s | 2.81 s | 14.83 s | 45.35 s | 41.51 s |
| Punishment for murder (BNS, 3) | 0.82 s | 2.06 s | 6.04 s | 29.20 s | 29.09 s |
| Punishment for murder (Telecom, 3) | 0.64 s | 1.37 s | 7.27 s | 15.60 s | 15.53 s |
| **Average** | — | **2.08 s** | — | **30.05 s** | **28.71 s** |

- Local generation speed: **18.9 tokens/s** average (18.4–19.2), versus 13.5 tokens/s while the summarization job was running.
- Local prompt processing took 5.9–11.0 s for 1,030–1,797 tokens (no cache this time).
- With the machine idle, Groq was about **14× faster** than the local model on average [COMPUTED: 30.05/2.08].
- Local answer time grows with answer length: 160 tokens took 15.6 s, 562 tokens took 45.4 s.
- **This idle run is the fair comparison and should be the one used in the report.** The earlier run shows the effect of sharing the model with a batch job.

**Groq vs local summary, same bill** (`report_assets/terminal_logs/T5_summary_groq_vs_local.txt`):
- Banking Regulation Amendment Bill 2020: Groq `qwen/qwen3.8-27b` **1,345 words**; local `qwen3:8b` **865 words**.
- Both have all 6 required sections.

**Missing results:**
- [MISSING: retrieval/answer quality metrics, e.g. citation accuracy, faithfulness, user rating]
- [MISSING: Groq vs local (qwen3:8b) summary quality comparison]
- [MISSING: summarization run time with Groq]

## 15. Screenshots and figures in the repo

All screenshots were captured from the real running project on 2026-12-03. Full details are in `report_assets/screenshots/INDEX.md`: what each shows, steps, and exact setup — local qwen3:8b; local Chroma because Qdrant Cloud was unreachable.

**Raw outputs:**
- Terminal outputs are saved as text in `report_assets/terminal_logs/` (T1–T6).
- Only the Next.js dev badge was hidden. Nothing was edited.

| File (`report_assets/screenshots/`) | Suggested caption | Report section |
|---|---|---|
| `01_home_page.png` | BillSense home screen: bills grouped by year, question box with suggested queries | System overview / UI |
| `02_bill_selected_example_questions.png` | Bill-specific suggested questions (DPDP Bill 2023) | UI / Features |
| `03_top_k_selector.png` | Selecting the number of retrieved sections (top-k) | Features / Retrieval |
| `04_answer_streaming.png` | Streaming answer generation with stage status | Implementation (SSE streaming) |
| `05_answer_complete.png` | Completed answer with section citations (92 s, local LLM) | Results |
| `06_answer_with_sources_full.png` | Full Q&A result: answer + retrieved sources | Results |
| `07_sources_table.png` | Retrieved source sections with relevance badge (shows display bug) | Results / Limitations |
| `08_bill_summary_tab.png` | Plain-language bill summary (DPDP 2023) | Results (summarization) |
| `09_bill_summary_full.png` | Complete generated summary (6 sections) | Appendix |
| `10_answer_bharatiya_nyaya_sanhita.png` | Q&A on Bharatiya Nyaya Sanhita 2023 with cited sections | Results |
| `11_edge_case_out_of_scope_question.png` | Out-of-scope question: reports gap but adds outside knowledge | Results / Limitations |
| `12_edge_case_backend_unreachable.png` | Error handling when backend is unreachable | Testing |
| `13_terminal_api_endpoints.png` | REST API requests and responses (incl. 404) | Implementation (API) |
| `14_terminal_pipeline_extract_chunk.png` | Extraction + section-aware chunking output (3,548 → 2,169 → 569) | Dataset / Preprocessing |
| `15_terminal_retrieval_top5.png` | Top-5 semantic retrieval with cosine distances | Methodology / Results |
| `16_terminal_local_llm_model.png` | Local LLM setup (qwen3:8b, Q4_K_M, Ollama, 100% GPU) | Tech stack / Implementation |
| `17_terminal_summary_groq_vs_local.png` | Cloud vs local model summary of the same bill | Results (comparison) |
| `18_terminal_local_summarization_run.png` | Summarization stage run with the local LLM (3 sections, 324 s, 779-word summary) | Implementation / Results |
| `19_terminal_latency_groq_vs_local.png` | Answer latency, Groq API vs local LLM, same prompts | Results (comparison) |
| `20_terminal_latency_groq_vs_local_idle.png` | Answer latency, Groq API vs local LLM, local model idle | Results (comparison, main figure) |

**Other images in the repo:**
- Only Next.js template icons: `frontend/public/*.svg` and `frontend/src/app/favicon.ico`.
- Text diagrams: ASCII architecture in `README.md` and `document.md`.

**Missing:**
- [MISSING: architecture/flow diagram image (can be drawn from Section 6)]
- [MISSING SCREENSHOT: Q&A in the normal Qdrant Cloud setup. Resume/recreate the cluster at cloud.qdrant.io (run `make embed` if it was deleted), then ask a question at http://localhost:3000]
- [MISSING SCREENSHOT: Q&A using the Groq cloud LLM, to show the faster cloud response time. Set `LLM_BACKEND=groq` in `.env`, restart with `make dev PYTHON=/usr/bin/python3`, ask the same question as in screenshot 05]

## 16. Limitations

**From code and repo state:**
1. **No evaluation or automated tests.** `tests/` is empty, and the Phase 7 evaluation was not done (`tests/`, `document.md`).
2. **Hallucination risk:**
   - The Q&A prompt tells the model to answer from "related provisions" instead of refusing (`src/generate.py`; commit `1343c18` "no refusals").
   - This is weaker grounding than the original "use ONLY the context" plan (`document.md` Phase 5).
3. **Coarse citations:**
   - Small sections are merged into ≥ 500-word chunks with headers joined by " | ", so a source may cover several sections (`src/chunking.py`).
   - Citations come from the LLM's text, not from a check against the source [INFERRED].
4. **Truncation:**
   - Embedding uses only the first 5000 chars of a chunk (`src/embed.py`).
   - Section summaries use the first 6000 chars (`src/summarize.py`).
   - Q&A context uses 1000 chars per chunk and at most 4000 words (`src/generate.py`).
   - Chunks can reach 3,431 words (Section 10), so parts of long chunks are never embedded, summarized or shown to the LLM [INFERRED].
5. **Regex chunking:** header detection depends on PDF formatting. It may split at numbered list items that are not sections [INFERRED from the `\d+\.\s+[A-Z]` pattern].
6. **Free-tier limits (Groq):** 200K tokens/day and 30 requests/min per key. The pipeline needs several keys and waits to work around these (`HANDOVER.md`, `src/llm.py`).
7. **Local LLM:**
   - It is slow (about 37 s per section, so a full run takes hours) (Section 14).
   - An 8B model may summarize less well than the 27B cloud model [INFERRED; not measured].
   - It cannot serve a hosted deployment that is not on the same machine [INFERRED].
8. **Relevance badge bug (confirmed in the running app):** `SourcesSection.tsx` shows `(1 - distance).toFixed(1)%`. A similarity of 0.4989 displays as "0.5%" instead of about "50%" (screenshot 07). **Fixed on 2026-12-03:** now `Math.round((1 - distance) * 100)%`, so the badge reads e.g. "36%". Screenshot 07 was taken before the fix.
9. **Legacy Streamlit app is broken [INFERRED from code]:**
   - `app/streamlit_app.py` reads `src['section_id']`, which retrieval no longer returns.
   - It also looks for summary files whose names contain spaces, which don't exist, and lists "Digital Personal Data Protection Act 2023", which does not match a bill id.
10. **Code duplication:** the RAG prompt is copied in `src/generate.py` and `backend/api.py`.
11. **Security / deployment:**
    - CORS allows all origins (`backend/api.py`).
    - There is no authentication, and no deployed URL is in the repo.
    - `chroma-server/` deploy config is not used by the current Qdrant code [INFERRED].
12. **Documentation drift:**
    - `README.md` says the vector DB is "Chroma (local)", but the code uses Qdrant when configured.
    - `HANDOVER.md` says "Next.js 15", but `package.json` has 16.3.8.
    - `README.md` "Sample Bills" lists 3 bills, but there are 16.
13. **Collection name limit:** names are cut to 63 chars, so two very long bill names could collide (`src/db.py`) [INFERRED].
14. **Year detection** takes the first 4-digit number in the bill name (`backend/api.py`, `extract_year`).
15. **No version pins** in `requirements.txt`, so installs are not reproducible.
16. **English only** [INFERRED]: no Hindi or other-language handling is in the code.
17. **Tables in PDFs lose structure:**
    - PyMuPDF extracts table columns as separate lists. Example: the DPDP penalty Schedule (`data/extracted/Digital_Personal_Data_Protection_Bill_2023.txt`, lines ~1318–1380).
    - The LLM then matched the wrong penalty to an offence (screenshot 05; Section 13 spot check).
18. **Answers can be partly wrong while looking confident:** see the Section 13 spot check (DPDP amounts, BNS Section 110 label). There is no automatic citation check.
19. **Outside knowledge leaks into answers:** for an out-of-scope question the model cited IPC Section 302, which is not in the retrieved text (screenshot 11).
20. **Single point of failure in the cloud vector DB:**
    - On 2026-12-03 the original Qdrant Cloud cluster had been removed (free tier, unused for weeks), so Q&A failed in the normal setup until a new cluster was created and all bills re-embedded.
    - The code does not fall back to Chroma automatically when Qdrant fails. It only uses Chroma when `QDRANT_URL` is empty (`src/db.py`).
21. **Slow local inference:**
    - Q&A took 57–92 s with the local 8B model while a summarization job shared it (Section 14).
    - Local summarization takes about 37 s per section.
22. **Outdated UI text:** the sidebar footer says "Powered by Groq + ChromaDB" (screenshot 01), but the default vector DB is Qdrant and the LLM can be local Ollama. **Fixed on 2026-12-03:** now "Powered by Groq / Ollama + Qdrant". Screenshot 01 was taken before the fix.

## 17. Future scope

Nothing is listed in TODO/FIXME comments (none found in `src/`, `backend/`, `app/`, `frontend/src/`). There is no issue tracker content in the repo.

From `document.md`, items planned but not built:
- Evaluation with a manual test set: citation accuracy, recall, faithfulness, Likert rating (Phase 7).
- Re-ranking step and chunk-size tuning to improve retrieval ("Risks & Mitigations").
- Deployment to a free cloud host ("Portfolio push"; Phase 6 mentions Streamlit Cloud).
- Demo link or video in the README (Phase 8 template).

From `README.md`, and the Dec 2026 local-LLM work:
- Compare local models (e.g. `qwen3:8b` vs `llama3.1:8b`) and Groq vs local summaries.

[INFERRED ideas, not in repo — only include if you agree]:
- Hindi / regional-language summaries.
- Comparing two versions of a bill (e.g. PDP 2019 vs DPDP 2023, both in the dataset).
- Citation verification against retrieved text.

[MISSING: your own future-scope points]

## 18. Team and roles

**From git** (`git shortlog -sne --all`):
- All 13 commits are by **Jaiprakash Sahu**:
  - 10 commits as `JaiprakashSahu <jaiprakash23100@iiitnr.edu.inm>`;
  - 3 merge commits as `JAIPRAKASH SAHU` (GitHub noreply).
- The email domain suggests IIIT Naya Raipur [INFERRED from `iiitnr.edu.in…`; note the email in git config ends in `.inm`, likely a typo].
- `README.md` "Author": Jaiprakash Sahu.

**Second developer:**
- "Nitish (second developer)" (`HANDOVER.md`).
- Branch `dev-nitish` exists but has no commits of its own; it points to `f930c8d` (`git log origin/dev-nitish`).

**AI assistance:**
- Several commits carry `Co-Authored-By: Claude Opus 4.6` (e.g. `1343c18`, `cd8eb9a`, `ad9c2db`).
- Commit `05ed84c` carries `Co-Authored-By: Claude Opus 5.5`.

**Missing:**
- [MISSING: full names, roll numbers and roles of all team members (e.g. Nitish's full name and contribution)]
- [MISSING: guide/supervisor name and designation]
- [MISSING: department, institute name (confirm IIIT Naya Raipur), semester/course code]

## 19. References, libraries and papers mentioned

**Papers:**
- No academic papers are cited anywhere in the repo.
- [MISSING: papers to cite, e.g. the original RAG paper, Sentence-BERT, any legal-NLP / summarization papers you read]

**Systems / sources:**
- MiAI Law (`document.md`).
- PRS Legislative Research, prsindia.org, and https://prsindia.org/billtrack (`document.md`, `HANDOVER.md`).
- Sansad, sansad.in; India Code, indiacode.nic.in (`document.md`).

**Libraries / services:**
- PyMuPDF; sentence-transformers (all-MiniLM-L6-v2); Qdrant / qdrant-client; Chroma.
- Groq API (console.groq.com); Qwen3 models (Groq `qwen/qwen3.8-27b`, Ollama `qwen3:8b`); Ollama (ollama.com).
- FastAPI, Uvicorn, Pydantic, python-dotenv, tqdm, httpx.
- Next.js, React, Tailwind CSS, marked, TypeScript.
- Streamlit (legacy); Render.com + Docker (Chroma server config).
- Sources: `requirements.txt`, `frontend/package.json`, `README.md`, `HANDOVER.md`, `chroma-server/`.

**Planned but not used:** Google Gemini 1.5 Pro, Gemini embedding-001, OpenRouter, Google Colab (`document.md`).

---

## QUESTIONS FOR THE STUDENT

Please answer these so the report can be completed:

**Title and team**
1. What is the exact title for the IEEE report? (§1)
2. Full names, roll numbers and roles of all team members. What did Nitish contribute? (§18)
3. Guide/supervisor name and designation. (§18)
4. Department, institute (is it IIIT Naya Raipur?), course name/code, semester, academic year. (§18)

**Problem, objectives, literature**
5. Any approved problem statement or synopsis text, and any statistic on how few people read bills. (§2)
6. Official objectives list from your synopsis, if any. (§3)
7. Literature survey: which papers or tools did you study, and what gaps did they have? (§4)
8. Which papers should be cited? (e.g. the RAG paper, Sentence-BERT, legal summarization papers) (§19)

**Data**
9. How were the 16 bills chosen, and when were they downloaded? (§10)

**Testing and results**
10. What manual testing did you do? (questions asked, bills checked, were the citations correct?) (§13)
11. Did you run any evaluation (citation accuracy, recall@5, faithfulness, user rating)? Please share the results. (§13, §14)
12. (Done) Local Q&A latency on an idle machine was measured: Groq average 2.08 s, local average 30.05 s. (§14)
13. How long did the Groq summarization run take? (§14)
14. The local-LLM (qwen3:8b) run finished (all 16 bills; about 11 h wall-clock including sleep). Please give your own Groq-vs-local quality comparison. (§14)

**Figures and screenshots**
15. An architecture/flow diagram image (or should one be drawn from §6?). (§15)
16. [MISSING SCREENSHOT] Q&A in the normal Qdrant Cloud setup. A new cluster now works (17 bills); screenshots 01–12 were taken earlier with local Chroma. Re-take them with Qdrant, or keep them? (§8.3, §15)
17. [MISSING SCREENSHOT] Q&A using the Groq cloud LLM (for a speed comparison): set `LLM_BACKEND=groq`, restart the app, ask the screenshot-05 question. (§15)

**Future scope**
18. Your own future-scope points, and do you agree with the inferred ideas in §17? (§17)
