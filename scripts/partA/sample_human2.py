"""KGE-DIAG Part A: second, targeted human sheet (after the outside review of 2026-12-15). Zero model calls.
  python -X utf8 sample_human2.py
60 cross-article nodes in six groups chosen to test the weak points, none of them in the first 30-node check.
The builder's type is NOT shown (the first sheet showed it), so these labels cannot lean on it.
Also an optional 16-node sheet of single-article nodes made only by the relation step (8 per graph): admission only.
Writes out/human2/sheet_human2_60.csv, sheet_human2_extra16.csv (blind, random order) and key2.json (keep away
from the annotator). Targeted groups, so results are counts per group, not population rates. Seed 20261215.
"""
import collections, csv, json, pathlib, random
import silver
from bridges import snippets
from path_split import norm, record_names

SEED = 20261215
HERE = pathlib.Path(__file__).parent
OUT = HERE / "out" / "human2"
ABSTRACT = {"unknown", "event", "concept", "method", "data"}
MERGE = {"HOMONYM", "MIXED"}
QUOTA = [("relation_only", 12), ("merge_flagged", 12), ("abstract_type_admissible", 8), ("generic_abstract_type", 10),
         ("generic_other_type", 4), ("approx_context_clean_qwen", 4), ("approx_context_clean_deepseek", 4)]


def load():
    key = json.loads((HERE / "out/human/key.json").read_text(encoding="utf-8"))
    first30 = {(key[r["id"].strip()]["build"], key[r["id"].strip()]["name"])
               for r in csv.DictReader(open(HERE / "out/human/labels_human.csv", encoding="utf-8-sig"))}
    gpt = {(key[r["id"]]["build"], key[r["id"]]["name"]): r["identity"] for r in csv.DictReader(open(HERE / "out/human/labels_gpt.csv", encoding="utf-8-sig"))}
    opus = {(r["build"], r["name"]): r for r in map(json.loads, open(HERE / "out/opus_all.jsonl", encoding="utf-8"))}
    nodes, graphs = [], {}
    for b in ("qwen", "deepseek"):
        rows = json.loads((HERE / "out" / b / "bridges.json").read_text(encoding="utf-8"))
        graphs[b] = silver.attach_texts(rows, b)
        sil = {}
        for fn in ("silver.jsonl", "silver_ctxfix.jsonl"):
            for l in (HERE / "out" / b / fn).read_text(encoding="utf-8").splitlines():
                r = json.loads(l)
                if r["label"]:
                    sil[r["name"]] = r["label"]
        ent, rel = record_names(silver.IDX[b])
        for r in rows:
            k = (b, r["name"])
            nodes.append(dict(row=r, build=b, name=r["name"], opus=opus[k], ds=sil[r["name"]], gpt=gpt.get(k),
                              first30=k in first30, approx=any(not s for s in r["snippets"].values()),
                              path="entity" if norm(r["name"]) in ent else "relation-only"))
    return nodes, graphs


def group(n):
    """First matching group wins, so the groups are disjoint."""
    ad, idn, typ = n["opus"]["admission"], n["opus"]["identity"], n["row"]["type"].lower()
    if n["build"] == "qwen" and n["path"] == "relation-only":
        return "relation_only"
    if {idn, n["ds"]["identity"], n["gpt"]} & MERGE:
        return "merge_flagged"
    if n["build"] == "qwen" and typ in ABSTRACT and ad == "SPC":
        return "abstract_type_admissible"
    if n["build"] == "qwen" and ad == "GEN":
        return "generic_abstract_type" if typ in ABSTRACT else "generic_other_type"
    if n["approx"] and ad == "SPC" and idn == "SAME" and n["ds"]["admission"] == "SPC" and n["ds"]["identity"] == "SAME":
        return "approx_context_clean_" + n["build"]
    return None


def text(row, g, hide_note=""):
    rels = [f"{row['name']} -- {(a.get('description') or a.get('keywords') or '')[:160]} -- {v}" for _, v, a in g.edges(row["name"], data=True)]
    lines = [l for l in silver.user(row, rels).split("\n") if not l.startswith("Type given by the builder:")]
    return hide_note + "\n".join(lines)


def single_article_relation_only(b, g, rng, k=8):
    """Nodes outside the labelled set: one article, created only as a relation endpoint."""
    import json as j
    chunks = j.loads((silver.IDX[b] / "kv_store_text_chunks.json").read_text(encoding="utf-8"))
    ent, rel = record_names(silver.IDX[b])
    pool = []
    for n, a in sorted(g.nodes(data=True)):
        by = {}
        for c in a.get("source_id", "").split("<SEP>"):
            if c in chunks:
                by.setdefault(chunks[c]["full_doc_id"], []).append(chunks[c]["content"])
        # the builder's fallback type marks a node it made for an unextracted relation endpoint
        if len(by) == 1 and a.get("entity_type", "").upper() == "UNKNOWN" and norm(n) not in ent and norm(n) in rel:
            pool.append(dict(name=n, type="", degree=g.degree(n), n_docs=1, snippets={d: snippets(n, t) for d, t in by.items()}, _texts=by))
    return pool, rng.sample(pool, min(k, len(pool)))


def main():
    rng = random.Random(SEED)
    nodes, graphs = load()
    pools = collections.defaultdict(list)
    for n in sorted(nodes, key=lambda n: (n["build"], n["name"])):
        if not n["first30"] and group(n):
            pools[group(n)].append(n)
    items = []
    for gname, q in QUOTA:
        for n in rng.sample(pools[gname], min(q, len(pools[gname]))):
            items.append(dict(build=n["build"], name=n["name"], group=gname, pool=len(pools[gname]), text=text(n["row"], graphs[n["build"]])))
    # six nodes = three names that are cross-article nodes in both graphs and labelled admissible in both
    taken = {(i["build"], i["name"]) for i in items}
    byname = collections.defaultdict(dict)
    for n in nodes:
        if n["opus"]["admission"] == "SPC" and not n["first30"] and (n["build"], n["name"]) not in taken and group(n) is None:
            byname[norm(n["name"])][n["build"]] = n
    both = sorted(k for k, v in byname.items() if len(v) == 2)
    for k in rng.sample(both, 3):
        for b in ("qwen", "deepseek"):
            n = byname[k][b]
            items.append(dict(build=b, name=n["name"], group="in_both_graphs", pool=len(both), text=text(n["row"], graphs[b])))
    rng.shuffle(items)
    extra = []
    for b in ("qwen", "deepseek"):
        pool, take = single_article_relation_only(b, graphs[b], rng)
        extra += [dict(build=b, name=r["name"], group="single_article_relation_only", pool=len(pool),
                       text=text(r, graphs[b], "(This node comes from ONE article. Answer ADMISSION only; write NA for identity.)\n")) for r in take]
    rng.shuffle(extra)
    OUT.mkdir(parents=True, exist_ok=True)
    key = {}
    for fn, its, pre in (("sheet_human2_60.csv", items, "B"), ("sheet_human2_extra16.csv", extra, "X")):
        with open(OUT / fn, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "node_and_contexts", "identity", "admission", "antecedent_if_REF", "note", "seconds"])
            for i, it in enumerate(its):
                it["id"] = f"{pre}{i + 1:03d}"
                w.writerow([it["id"], it["text"], "", "", "", "", ""])
                key[it["id"]] = {k: v for k, v in it.items() if k not in ("text", "id")}
    (OUT / "key2.json").write_text(json.dumps(key, indent=1, ensure_ascii=False), encoding="utf-8")
    print("pools:", {k: len(v) for k, v in pools.items()}, "names in both graphs:", len(both))
    print("sheet:", sorted(collections.Counter(i["group"] for i in items).items()), "extra:", collections.Counter((i["build"], i["pool"]) for i in extra))
    assert len(items) == 60 and len({(i["build"], i["name"]) for i in items}) == 60
    assert not any("Type given by the builder" in i["text"] for i in items + extra)
    assert not any(n["first30"] for n in nodes if (n["build"], n["name"]) in {(i["build"], i["name"]) for i in items})


if __name__ == "__main__":
    main()
