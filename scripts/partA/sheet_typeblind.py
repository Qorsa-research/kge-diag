"""KGE-DIAG Part A: type-hidden relabel sheets, to measure whether labels lean on the builder's type. Zero model calls.
  python -X utf8 sheet_typeblind.py
Small-model graph only: the 139 nodes the type rule flags (fallback or abstract type) and 139 random unflagged nodes.
Same contexts and relations as the original sheets, minus the "Type given by the builder" line. Random order.
Writes out/typeblind/batch_<k>.csv (id, node_and_contexts) and out/typeblind_key.json (outside the annotators' folder).
Seed 20261215."""
import csv, json, pathlib, random
import silver

HERE = pathlib.Path(__file__).parent
OUT = HERE / "out" / "typeblind"
ABSTRACT = {"unknown", "event", "concept", "method", "data"}
N_BATCH = 8
rng = random.Random(20261215)
rows = json.loads((HERE / "out/qwen/bridges.json").read_text(encoding="utf-8"))
g = silver.attach_texts(rows, "qwen")
flag = [r for r in rows if r["type"].lower() in ABSTRACT]
rest = rng.sample(sorted((r for r in rows if r["type"].lower() not in ABSTRACT), key=lambda r: r["name"]), len(flag))
assert len(flag) == 139
items = [(r, True) for r in flag] + [(r, False) for r in rest]
rng.shuffle(items)
OUT.mkdir(parents=True, exist_ok=True)
key = {}
for k in range(N_BATCH):
    with open(OUT / f"batch_{k + 1}.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "node_and_contexts"])
        for i, (r, fl) in enumerate(items):
            if i % N_BATCH == k:
                rels = [f"{r['name']} -- {(a.get('description') or a.get('keywords') or '')[:160]} -- {v}" for _, v, a in g.edges(r["name"], data=True)]
                text = "\n".join(l for l in silver.user(r, rels).split("\n") if not l.startswith("Type given by the builder:"))
                assert "Type given by the builder" not in text
                key[f"T{i + 1:03d}"] = {"name": r["name"], "type_flagged": fl}
                w.writerow([f"T{i + 1:03d}", text])
(HERE / "out/typeblind_key.json").write_text(json.dumps(key, indent=1, ensure_ascii=False), encoding="utf-8")
print(len(items), "items in", N_BATCH, "batches;", sum(v["type_flagged"] for v in key.values()), "type-flagged")
