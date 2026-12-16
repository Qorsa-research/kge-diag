"""KGE-DIAG Part A: LightRAG 1.5.7 index of the 50 MultiHop-RAG sports articles, with one of the two extractors.
  python build_graph.py <qwen|deepseek> [N]     N < 50 is a smoke build into out/idx_smoke<N>_<build>
Settings as in the paper: default prompts, 1,200-token chunks, overlap 100, no gleaning, temperature 0, sequential.
Environment:
  KGE_MHRAG_CORPUS  path to MultiHop-RAG's corpus.json (fetch it from the dataset's own page)
  KGE_EMBED_URL     a text-embeddings-inference /embed endpoint serving Qwen3-Embedding-0.6B (1,024 dimensions)
  KGE_QWEN_URL      (qwen) chat-completions URL of a llama.cpp server running Qwen3-4B-Instruct-2507, Q4_K_M
  KG_LLM_ENDPOINT, KG_LLM_API_KEY   (deepseek) see ../llm.py
This script merges the two build scripts that were run for the paper into one configurable file; it has not been
re-run end to end in this form. A rebuild will not reproduce the released graphs node for node: extraction with a
local quantised model and with a hosted model is not bit-stable across machines and service versions.
"""
import asyncio, hashlib, json, os, pathlib, random, sys, time
import httpx, numpy as np

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import llm as client  # noqa: E402

SEED, N_FULL = 20261022, 50
BUILD = sys.argv[1]
MODEL = {"qwen": "qwen3-4b-q4km", "deepseek": "DeepSeek-V4-Flash"}[BUILD]
N = int(sys.argv[2]) if len(sys.argv) > 2 else N_FULL
WD = HERE / "out" / (f"idx_sports50_{BUILD}" if N == N_FULL else f"idx_smoke{N}_{BUILD}")
CALLS = {"llm": 0}


def docs():
    c = json.load(open(os.environ["KGE_MHRAG_CORPUS"], encoding="utf-8"))
    sp = [d for d in c if d["category"] == "sports"]
    random.seed(SEED)
    return random.sample(sp, N_FULL)[:N]


async def llm(prompt, system_prompt=None, history_messages=None, **kw):
    assert not history_messages, "gleaning is off; no history expected"
    if BUILD == "qwen":
        msgs = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + [{"role": "user", "content": prompt}]
        async with httpx.AsyncClient(timeout=1800) as c:
            r = await c.post(os.environ["KGE_QWEN_URL"], json={
                "messages": msgs, "temperature": 0, "max_tokens": 4096, "top_k": 0, "top_p": 1.0, "min_p": 0.0,
                "repeat_penalty": 1.0, "seed": 0, "cache_prompt": False})
            r.raise_for_status()
        reply = r.json()["choices"][0]["message"]["content"] or ""
    else:
        client.MODEL = MODEL
        reply, meta = await asyncio.to_thread(client.call, system_prompt or "", prompt, max_tokens=4096)
        if meta.get("error"):
            raise RuntimeError("model call failed: " + meta["error"])
    CALLS["llm"] += 1
    return reply


async def embed(texts, **kw):
    out = []
    async with httpx.AsyncClient(timeout=600) as c:
        for i in range(0, len(texts), 16):
            r = await c.post(os.environ["KGE_EMBED_URL"], json={"inputs": texts[i:i + 16], "truncate": True})
            r.raise_for_status()
            out += r.json()
    return np.array(out, dtype=np.float32)


async def main():
    from lightrag import LightRAG
    from lightrag.utils import EmbeddingFunc
    from lightrag.kg.shared_storage import initialize_pipeline_status
    WD.mkdir(parents=True, exist_ok=True)
    rag = LightRAG(working_dir=str(WD), llm_model_func=llm, llm_model_name=MODEL,
                   embedding_func=EmbeddingFunc(embedding_dim=1024, func=embed, model_name="qwen3-embedding-0.6b",
                                                supports_asymmetric=True),
                   enable_llm_cache=True, enable_llm_cache_for_entity_extract=True, entity_extract_max_gleaning=0,
                   llm_model_max_async=1, max_parallel_insert=1, embedding_func_max_async=1,
                   chunk_token_size=1200, chunk_overlap_token_size=100)
    await rag.initialize_storages()
    await initialize_pipeline_status()
    ds = docs()
    t0 = time.time()
    await rag.ainsert([d["title"] + "\n\n" + d["body"] for d in ds], ids=[f"doc-{i:02d}" for i in range(len(ds))],
                      file_paths=[d["url"] for d in ds])
    await rag.finalize_storages()
    status = json.loads((WD / "kv_store_doc_status.json").read_text(encoding="utf-8"))
    bad = [k for k, v in status.items() if v.get("status") != "processed"]
    (WD / "build_meta.json").write_text(json.dumps(dict(model=MODEL, seconds=round(time.time() - t0), llm_calls=CALLS["llm"],
                                                        unprocessed=bad, docs=[d["url"] for d in ds])))
    print("done", round(time.time() - t0), "s", CALLS["llm"], "calls", len(bad), "unprocessed articles")
    assert not bad, bad


if __name__ == "__main__":
    asyncio.run(main())
