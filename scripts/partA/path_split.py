"""KGE-DIAG Part A: split cross-document nodes by the step that created them. Read-only, no model calls.
  python -I path_split.py
A node is "entity" if its name occurs in an entity row of the builder's raw extraction replies,
"relation-only" if it occurs only as a relation endpoint (LightRAG then creates it with type UNKNOWN).
Admission labels are the Opus census (out/opus_all.jsonl).
"""
import collections, json, pathlib, re, sys
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
from bridges import index  # noqa: E402  (KGE_QWEN_IDX / KGE_DEEPSEEK_IDX, else out/idx_sports50_<build>)
IDX = {b: index(b) for b in ("qwen", "deepseek")}
D = "<|#|>"


def norm(s):
    # ponytail: my own name normalisation, not LightRAG's; every cross-document node matches, 37 whole-graph UNKNOWN nodes do not
    return re.sub(r"\s+", " ", s.strip().strip("\"'`").strip()).casefold()


def graph_types(idx):
    root = ET.parse(next(idx.glob("*.graphml"))).getroot()
    ns = root.tag.split("}")[0][1:]
    keys = {k.get("id"): k.get("attr.name") for k in root.findall(f"{{{ns}}}key")}
    return {n.get("id"): {keys[x.get("key")]: x.text or "" for x in n.findall(f"{{{ns}}}data")}.get("entity_type", "")
            for n in root.iter(f"{{{ns}}}node")}


def record_names(idx):
    ent, rel = set(), set()
    for v in json.load(open(idx / "kv_store_llm_response_cache.json", encoding="utf-8")).values():
        if v.get("cache_type") != "extract":
            continue
        for line in v["return"].splitlines():
            f = [x.strip() for x in line.split(D)]
            if f[0].lower() == "entity" and len(f) == 4:
                ent.add(norm(f[1]))
            elif f[0].lower() == "relation" and len(f) == 5:
                rel.update((norm(f[1]), norm(f[2])))
    return ent, rel


def split(build):
    types = graph_types(IDX[build])
    ent, rel = record_names(IDX[build])
    path = lambda n: "entity" if norm(n) in ent else "relation-only" if norm(n) in rel else "unmatched"
    opus = {r["name"]: r["admission"] for r in map(json.loads, open(HERE / "out/opus_all.jsonl", encoding="utf-8")) if r["build"] == build}
    bridges = json.load(open(HERE / f"out/{build}/bridges.json", encoding="utf-8"))
    rows = [(path(b["name"]), types[b["name"]], opus[b["name"]]) for b in bridges]
    whole = collections.Counter((path(n), t.upper() == "UNKNOWN") for n, t in types.items())
    return rows, whole


if __name__ == "__main__":
    for build in ("qwen", "deepseek"):
        rows, whole = split(build)
        print(f"\n{build}: {sum(whole.values())} nodes; type UNKNOWN {sum(v for (p, u), v in whole.items() if u)}"
              f" (relation-only {whole['relation-only', True]}, entity {whole['entity', True]}, unmatched {whole['unmatched', True]})")
        print(f"cross-document nodes: {len(rows)}")
        for p in ("entity", "relation-only", "unmatched"):
            sub = [r for r in rows if r[0] == p]
            if sub:
                bad = [r for r in sub if r[2] != "SPC"]
                print(f"  {p:13s} n={len(sub):3d}  UNKNOWN={sum(r[1].upper() == 'UNKNOWN' for r in sub):3d}  not SPC={len(bad):3d} ({len(bad) / len(sub):.1%})"
                      f"  classes={dict(collections.Counter(r[2] for r in bad))}")
                if p == "entity" and bad:
                    print(f"    builder types of entity-step non-entities: {collections.Counter(r[1] for r in bad).most_common()}")
    # Type-field rule, chosen after labelling (post hoc): fallback type or one of four abstract types.
    import csv
    ABSTRACT = {"unknown", "event", "concept", "method", "data"}
    q, _ = split("qwen")
    flag = [r for r in q if r[1].lower() in ABSTRACT]
    tp = sum(r[2] != "SPC" for r in flag); pos = sum(r[2] != "SPC" for r in q)
    print(f"\ntype rule, qwen census (Opus): flagged {len(flag)}, correct {tp} (precision {tp / len(flag):.1%}), recall {tp}/{pos} ({tp / pos:.1%})")
    types = graph_types(IDX["qwen"])
    key = json.load(open(HERE / "out/human/key.json", encoding="utf-8"))
    gpt = {r["id"]: r["admission"] for r in csv.DictReader(open(HERE / "out/human/labels_gpt.csv", encoding="utf-8-sig"))}
    s = [(types[key[i]["name"]].lower() in ABSTRACT, a != "SPC") for i, a in gpt.items() if key[i]["build"] == "qwen"]
    print(f"type rule, qwen sample (GPT reference): n={len(s)}, flagged {sum(f for f, _ in s)}, correct {sum(f and y for f, y in s)}, positives {sum(y for _, y in s)}")
    assert (len(flag), tp, pos) == (139, 123, 141), "type-rule counts changed"
    assert len(q) == 529 and sum(r[2] != "SPC" for r in q) == 141, "population or Opus census changed"
    assert collections.Counter(r[0] for r in q) == {"entity": 485, "relation-only": 44}, "path split changed"
