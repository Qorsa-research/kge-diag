"""KGE-DIAG Part A: blind sheets for a second-model pass over EVERY cross-article node (owner: "Yes, label all").
Skips the 100 nodes the Opus annotator already labelled. Random order across both builds, seed 20261211.
Writes out/human_all/batch_<k>.csv (id, node_and_contexts) and out/key_all.json (id -> build, name; kept outside the annotators' folder). Zero model calls."""
import csv, json, pathlib, random
import silver

HERE = pathlib.Path(__file__).parent
OUT = HERE / "out" / "human_all"
N_BATCH = 8
key = json.loads((HERE / "out/human/key.json").read_text(encoding="utf-8"))
done_ids = {r["id"] for r in csv.DictReader(open(HERE / "out/human/labels_opus.csv", encoding="utf-8-sig"))}
done = {(key[i]["build"], key[i]["name"]) for i in done_ids}
items = []
for build in ("qwen", "deepseek"):
    rows = json.loads((HERE / "out" / build / "bridges.json").read_text(encoding="utf-8"))
    g = silver.attach_texts(rows, build)
    for row in rows:
        if (build, row["name"]) in done:
            continue
        rels = [f"{row['name']} -- {(a.get('description') or a.get('keywords') or '')[:160]} -- {v}" for _, v, a in g.edges(row["name"], data=True)]
        items.append(dict(build=build, name=row["name"], text=silver.user(row, rels)))
random.Random(20261211).shuffle(items)
OUT.mkdir(exist_ok=True)
for i, it in enumerate(items):
    it["id"] = f"N{i + 1:03d}"
for k in range(N_BATCH):
    with open(OUT / f"batch_{k + 1}.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "node_and_contexts"])
        for it in items[k::N_BATCH]:
            w.writerow([it["id"], it["text"]])
(OUT.parent / "key_all.json").write_text(json.dumps({it["id"]: {"build": it["build"], "name": it["name"]} for it in items}, indent=1, ensure_ascii=False), encoding="utf-8")
assert len(items) == 841 - 100, len(items)
print(len(items), "items in", N_BATCH, "batches")
