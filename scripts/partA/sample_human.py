"""KGE-DIAG Part A: stratified human-review sample (deviation D3). Zero model calls.
Strata = build x silver identity group. Writes (all under out/human/, git-ignored because the sheet quotes article text):
  sheet.csv   blind sheet in random order: item id, node name, builder type, contexts, relations. No build, no silver label.
  key.json    item id -> build, name, stratum, N_h, n_h, sampling probability, silver label, double-label flag.
Seed 20261211. Run: python -X utf8 sample_human.py   (venv with networkx)
"""
import csv, json, pathlib, random
import networkx as nx
import silver

SEED, N_DOUBLE = 20261211, 100
HERE = pathlib.Path(__file__).parent
QUOTA = {("qwen", "SAME"): 30, ("qwen", "GENERIC"): 25, ("qwen", "ARTIFACT"): 15, ("qwen", "IDENTITY_ERR"): 10**9,
         ("deepseek", "SAME"): 44, ("deepseek", "NOT_SAME"): 10**9}  # 10**9 = take the whole stratum


def stratum(build, ident):
    if build == "deepseek":
        return "SAME" if ident == "SAME" else "NOT_SAME"
    return ident if ident in ("SAME", "GENERIC", "ARTIFACT") else "IDENTITY_ERR"  # HOMONYM, MIXED, METONYMY


def main():
    rng, items = random.Random(SEED), []
    for build in ("qwen", "deepseek"):
        rows = {r["name"]: r for r in json.loads((HERE / "out" / build / "bridges.json").read_text(encoding="utf-8"))}
        sil = {}
        for fn in ("silver.jsonl", "silver_ctxfix.jsonl"):  # D4: the context-fixed relabel overrides the first pass
            for l in (HERE / "out" / build / fn).read_text(encoding="utf-8").splitlines():
                r = json.loads(l)
                if r["label"]:
                    sil[r["name"]] = r
        sil = list(sil.values())
        g = silver.attach_texts(list(rows.values()), build)
        by = {}
        for s in sorted(sil, key=lambda s: s["name"]):
            by.setdefault(stratum(build, s["label"]["identity"]), []).append(s)
        for st, pool in sorted(by.items()):
            take = rng.sample(pool, min(QUOTA[(build, st)], len(pool)))
            for s in take:
                row = rows[s["name"]]
                rels = [f"{row['name']} -- {(a.get('description') or a.get('keywords') or '')[:160]} -- {v}" for _, v, a in g.edges(row["name"], data=True)]
                items.append(dict(build=build, name=s["name"], stratum=st, N_h=len(pool), n_h=len(take), p=round(len(take) / len(pool), 4),
                                  silver=s["label"], text=silver.user(row, rels)))
    rng.shuffle(items)
    for i, it in enumerate(items):
        it["id"] = f"A{i + 1:03d}"
    for it in rng.sample(items, min(N_DOUBLE, len(items))):
        it["double"] = True
    out = HERE / "out" / "human"
    out.mkdir(exist_ok=True)
    with open(out / "sheet.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "second_annotator", "node_and_contexts", "identity", "admission", "antecedent_if_REF", "note"])
        for it in items:
            w.writerow([it["id"], "yes" if it.get("double") else "", it["text"], "", "", "", ""])
    (out / "key.json").write_text(json.dumps({it["id"]: {k: v for k, v in it.items() if k != "text"} for it in items}, indent=1, ensure_ascii=False), encoding="utf-8")
    import collections
    print(len(items), "items;", sum(bool(it.get("double")) for it in items), "double;",
          sorted(collections.Counter((it["build"], it["stratum"], it["N_h"], it["n_h"]) for it in items).items()))
    assert len({it["id"] for it in items}) == len(items) and all(0 < it["p"] <= 1 for it in items)


main()
