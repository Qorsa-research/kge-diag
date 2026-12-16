"""KGE-DIAG Part A silver labels: one DeepSeek-V4-Flash call per cross-article node, both builds, one prompt.
  python -X utf8 silver.py <qwen|deepseek> [--dry | --smoke | --ctxfix]
Reads out/<build>/bridges.json (from bridges.py) and the build's graph for relations.
Writes out/<build>/silver.jsonl (resume-safe: rows with a parsed label are not redone).
--smoke: 20 random nodes; exits 1 if under 95% parse. Temperature 0, fixed seed (../llm.py).
The judge is not told which model built the graph. On the deepseek build the judge is the extractor (flagged in the paper).
"""
import hashlib, json, pathlib, random, re, sys, threading
from concurrent.futures import ThreadPoolExecutor
import networkx as nx

HERE = pathlib.Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import llm as grok  # noqa: E402

MODEL, THREADS, SEED, MAX_TOKENS = "DeepSeek-V4-Flash", 3, 20261211, 300
grok.MODEL = MODEL
from bridges import index  # noqa: E402  (KGE_QWEN_IDX / KGE_DEEPSEEK_IDX, else out/idx_sports50_<build>)
IDX = {b: index(b) for b in ("qwen", "deepseek")}
IDENTITY = ("SAME", "HOMONYM", "MIXED", "METONYMY", "GENERIC", "ARTIFACT")
ADMISSION = ("SPC", "GEN", "ROLE", "CLS", "REF", "JNK", "UNS")

SYSTEM = """You audit nodes of a knowledge graph that a language model built from news articles. Each node was created from mentions in two or more different articles. You answer two separate questions about one node.

Question 1, IDENTITY: do the articles refer to the same real-world thing with this node?
- SAME: every article refers to the same real-world entity. Alias variants of one entity count as SAME.
- HOMONYM: the same name refers to different real-world entities in different articles (for example "Wilson" is one player in one article and another player in a second article).
- MIXED: some articles share a referent and at least one refers to something else.
- METONYMY: the articles use the name for closely related but distinct things, such as a city in one article and that city's team in another, or a club and its stadium.
- GENERIC: a kind term or document-relative phrase ("the team", "fans", "the league", "quarterback") that refers to different things, or to no specific thing, across articles.
- ARTIFACT: not an entity at all: a verb or relation phrase, a sentence fragment, or a formatting token.

Question 2, ADMISSION: judging the node's name string in its contexts, should it exist as an entity node? Ask in this order and stop at the first yes.
1. JNK: debris, a fragment, or meaningless.
2. REF: it only points back to something named elsewhere (a pronoun, "the group", "the company").
3. CLS: it contains a verb or a full proposition, or chains several facts, or joins two entities in one name.
4. ROLE: a position or function, not who fills it ("the coach", "a spokesperson").
5. GEN: a kind, category, plural or quantified set ("fans", "several clubs", "playoff games").
6. SPC: one identifiable real-world thing. Names win: a named instance is SPC even if long. A named event ("Super Bowl LVII") is SPC. A bare date, number or amount is JNK.
Use UNS only when the contexts are not enough to decide.

Judge from the contexts given, not from world knowledge. Answer with one JSON object and nothing else:
{"identity": "<one of SAME|HOMONYM|MIXED|METONYMY|GENERIC|ARTIFACT>", "admission": "<one of SPC|GEN|ROLE|CLS|REF|JNK|UNS>", "reason": "<at most 25 words>"}"""


def fallback(name, texts, width=160):
    """Deviation D4: the builder often rewrites a name, so the exact string is missing from the article.
    Match the longest name word (4+ letters) instead; failing that, show the start of the source passage."""
    for w in sorted({w for w in re.findall(r"[^\W\d_]{4,}", name)}, key=lambda w: (-len(w), w)):
        for t in texts:
            m = re.search(r"\b" + re.escape(w) + r"\b", t, re.I)
            if m:
                return f"(exact name not in this article; matched on \"{w}\") ..." + t[max(0, m.start() - width): m.end() + width].replace("\n", " ") + "..."
    return "(name not found in this article; start of the passage it was extracted from) " + (texts[0][:2 * width].replace("\n", " ") + "..." if texts else "")


def attach_texts(rows, build):
    """Add row['_texts'] = {doc: [chunk text]} from the build's own stores (same join as bridges.py)."""
    g = nx.read_graphml(next(IDX[build].glob("*.graphml")))
    chunks = json.loads((IDX[build] / "kv_store_text_chunks.json").read_text(encoding="utf-8"))
    for r in rows:
        by = {}
        for c in g.nodes[r["name"]].get("source_id", "").split("<SEP>"):
            if c in chunks:
                by.setdefault(chunks[c]["full_doc_id"], []).append(chunks[c]["content"])
        r["_texts"] = by
    return g


def user(row, rels):
    lines = [f"Node name: {row['name']}", f"Type given by the builder: {row['type'] or 'none'}", "", "Contexts (one or two per article):"]
    for d, ss in list(row["snippets"].items())[:6]:
        for s in ss[:2]:
            lines.append(f"- [{d}] ...{s}...")
        if not ss:
            lines.append(f"- [{d}] {fallback(row['name'], (row.get('_texts') or {}).get(d, []))}")
    if len(row["snippets"]) > 6:
        lines.append(f"(the node spans {row['n_docs']} articles; 6 shown)")
    lines += ["", "Relations of this node in the graph:"] + ([f"- {r}" for r in rels[:8]] or ["- none"])
    return "\n".join(lines)


def parse(reply):
    m = re.search(r"\{.*\}", reply or "", re.S)
    try:
        d = json.loads(m.group(0))
        if d.get("identity") in IDENTITY and d.get("admission") in ADMISSION:
            return {"identity": d["identity"], "admission": d["admission"], "reason": str(d.get("reason", ""))[:300]}
    except Exception:
        pass
    return None


def main(build, mode):
    out_dir = HERE / "out" / build
    rows = json.loads((out_dir / "bridges.json").read_text(encoding="utf-8"))
    g = attach_texts(rows, build)
    if mode == "--ctxfix":  # D4: redo only nodes that had an article with no context; first-pass rows are kept
        rows = [r for r in rows if any(not ss for ss in r["snippets"].values())]
    out = out_dir / {"--smoke": "silver_smoke.jsonl", "--ctxfix": "silver_ctxfix.jsonl"}.get(mode, "silver.jsonl")
    done = {}
    if out.exists():
        for l in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(l)
            if r.get("label"):
                done[r["name"]] = r
    if mode == "--smoke":
        random.seed(SEED)
        rows = random.sample(rows, 20)
    todo = [r for r in rows if r["name"] not in done]
    print(build, "nodes", len(rows), "to call", len(todo))
    if mode == "--dry":
        return
    grok.creds()
    lock = threading.Lock()

    def work(row):
        rels = [f"{row['name']} -- {(a.get('description') or a.get('keywords') or '')[:160]} -- {v}" for _, v, a in g.edges(row["name"], data=True)]
        u = user(row, rels)
        reply, meta = grok.call(SYSTEM, u, max_tokens=MAX_TOKENS)
        rec = {"build": build, "name": row["name"], "type": row["type"], "degree": row["degree"], "n_docs": row["n_docs"],
               "prompt_sha": hashlib.sha256((SYSTEM + "\n" + u).encode()).hexdigest(), "reply": reply, "label": parse(reply),
               "judge": MODEL, "meta": meta}
        with lock:
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec["label"] is not None

    with ThreadPoolExecutor(THREADS) as ex:
        ok = list(ex.map(work, todo))
    n_ok = sum(ok) + (0 if mode == "--smoke" else len(done))
    print("parsed", n_ok, "of", len(rows))
    if mode == "--smoke" and sum(ok) < 0.95 * len(todo):
        sys.exit(1)


def _check():
    assert 'matched on "Africa"' in fallback("South Africa Rugby Team", ["The Springboks of South Africa won."])
    assert fallback("XY", ["Some passage"]).startswith("(name not found")
    assert parse('x {"identity": "SAME", "admission": "SPC", "reason": "r"} y')["admission"] == "SPC"
    assert parse('{"identity": "same", "admission": "SPC"}') is None and parse("") is None


if __name__ == "__main__":
    _check()
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "")
