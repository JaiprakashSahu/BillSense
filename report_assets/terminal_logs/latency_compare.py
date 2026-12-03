"""Compare answer latency: Groq API vs local Ollama, same retrieval + same prompt.

Run from the Chroma-mode backend copy (its .env has no QDRANT_URL, so local Chroma is used).
Mirrors the project's Q&A path: src.retrieve.retrieve_relevant_chunks + src.generate.RAG_PROMPT,
context = top-k chunks x 1000 chars (<= 4000 words), max_tokens = 2048.
"""
import json, os, sys, time
sys.path.insert(0, ".")
import httpx
from groq import Groq
from src.retrieve import retrieve_relevant_chunks
from src.generate import RAG_PROMPT

QUESTIONS = [
    ("Digital_Personal_Data_Protection_Bill_2023", "What are the penalties for data breaches?", 5),
    ("Bharatiya_Nyaya_Sanhita_2023", "What is the punishment for murder?", 3),
    ("Telecommunications_Bill_2023", "What is the punishment for murder?", 3),
]
GROQ_MODEL = "qwen/qwen3.8-27b"          # src/llm.py GROQ_MODEL
LOCAL_MODEL = "qwen3:8b"                 # src/llm.py OLLAMA_MODEL
MAX_TOKENS = 2048                        # src/generate.py / backend/api.py
BUSY = False                             # True when another job (e.g. summarization) shares the Ollama server


def build_prompt(bill, q, k):
    t = time.time()
    chunks = retrieve_relevant_chunks(q, bill, top_k=k)
    ctx = "\n\n---\n\n".join(f"[Section: {c['section_header']}]\n{c['content'][:1000]}" for c in chunks)
    if len(ctx.split()) > 4000:
        ctx = " ".join(ctx.split()[:4000])
    return RAG_PROMPT.format(context=ctx, query=q), time.time() - t


def run_groq(prompt):
    client = Groq(api_key=os.environ["GROQ_API_KEY"].strip())
    t0 = time.time(); first = None; text = ""; usage = None
    stream = client.chat.completions.create(model=GROQ_MODEL, messages=[{"role": "user", "content": prompt}],
                                            max_tokens=MAX_TOKENS, stream=True)
    for ch in stream:
        d = ch.choices[0].delta.content if ch.choices else None
        if d:
            if first is None:
                first = time.time() - t0
            text += d
        u = getattr(ch, "usage", None) or getattr(getattr(ch, "x_groq", None), "usage", None)
        if u:
            usage = u
    total = time.time() - t0
    out_tok = getattr(usage, "completion_tokens", None)
    return {"ttft": first, "total": total, "out_tokens": out_tok, "words": len(text.split()),
            "has_think": "<think>" in text}


def run_ollama(prompt):
    payload = {"model": LOCAL_MODEL, "messages": [{"role": "user", "content": prompt}], "stream": True,
               "think": False, "options": {"num_ctx": 16384, "num_predict": MAX_TOKENS}}
    t0 = time.time(); first = None; text = ""; stats = {}
    with httpx.stream("POST", "http://localhost:11434/api/chat", json=payload, timeout=900) as r:
        for line in r.iter_lines():
            if not line.strip():
                continue
            d = json.loads(line)
            tok = d.get("message", {}).get("content", "")
            if tok:
                if first is None:
                    first = time.time() - t0
                text += tok
            if d.get("done"):
                stats = d
    total = time.time() - t0
    ns = 1e9
    prompt_s = stats.get("prompt_eval_duration", 0) / ns
    gen_s = stats.get("eval_duration", 0) / ns
    n_out = stats.get("eval_count", 0)
    return {"ttft": first, "total": total, "out_tokens": n_out, "words": len(text.split()),
            "prompt_tokens": stats.get("prompt_eval_count"), "prompt_eval_s": prompt_s,
            "gen_s": gen_s, "tok_per_s": (n_out / gen_s) if gen_s else None,
            "load_s": stats.get("load_duration", 0) / ns, "compute_s": prompt_s + gen_s,
            "has_think": "<think>" in text}


def f(x, nd=2):
    return "-" if x is None else f"{x:.{nd}f}"


print(f"Groq model: {GROQ_MODEL} (cloud API)   Local model: {LOCAL_MODEL} (Ollama on Apple M4, 16 GB)")
print("NOTE: the local model was also serving a full 16-bill summarization job during this test.\n" if BUSY else "NOTE: local model idle (no other job running) during this test.\n")
rows = []
for bill, q, k in QUESTIONS:
    prompt, rt = build_prompt(bill, q, k)
    g = run_groq(prompt)
    o = run_ollama(prompt)
    rows.append((bill, q, k, rt, g, o))
    print(f"Q: {q}  [{bill}, top-k={k}]  retrieval {rt:.2f}s, prompt {len(prompt.split())} words")
    print(f"   Groq API : first word {f(g['ttft'])}s | total {f(g['total'])}s | {g['out_tokens']} tokens out, {g['words']} words")
    print(f"   Local    : first word {f(o['ttft'])}s | total {f(o['total'])}s | {o['out_tokens']} tokens out, {o['words']} words")
    print(f"              Ollama compute only: prompt {o['prompt_tokens']} tok in {f(o['prompt_eval_s'])}s + "
          f"generation {f(o['gen_s'])}s ({f(o['tok_per_s'],1)} tok/s) = {f(o['compute_s'])}s\n")

print("SUMMARY (seconds)")
print(f"{'Question':52s} {'Groq total':>10s} {'Local total':>12s} {'Local compute-only':>19s}")
for bill, q, k, rt, g, o in rows:
    label = f"{q} ({bill.split('_')[0]})"[:52]
    print(f"{label:52s} {f(g['total']):>10s} {f(o['total']):>12s} {f(o['compute_s']):>19s}")
avg = lambda xs: sum(xs) / len(xs)
print(f"{'Average':52s} {f(avg([r[4]['total'] for r in rows])):>10s} {f(avg([r[5]['total'] for r in rows])):>12s} "
      f"{f(avg([r[5]['compute_s'] for r in rows])):>19s}")
print(f"Local generation speed: {f(avg([r[5]['tok_per_s'] for r in rows]),1)} tokens/s (avg)")
