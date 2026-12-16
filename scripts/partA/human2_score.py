"""KGE-DIAG Part A: score the second, targeted human check (60 nodes, builder type hidden) against the model labels.
  python -X utf8 human2_score.py [labelled sheet.csv]     Zero model calls. Inputs: out/human2/key2.json and the released nodes.csv.
Writes out/human2_labels.csv (node, group, labels, seconds; the annotator's notes stay out) for the release."""
import collections, csv, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))  # so it also runs with python -I
from agreement import kappa

HERE = pathlib.Path(__file__).parent
ID, AD = ("SAME", "HOMONYM", "MIXED", "METONYMY", "GENERIC", "ARTIFACT"), ("SPC", "GEN", "ROLE", "CLS", "REF", "JNK", "UNS")
key = json.loads((HERE / "out/human2/key2.json").read_text(encoding="utf-8"))
NODES = next(p for p in (HERE / "../release/partA/nodes.csv", HERE / "../../partA/nodes.csv") if p.exists())  # workspace or release layout
nodes = {(r["build"], r["node"]): r for r in csv.DictReader(open(NODES, encoding="utf-8"))}
SHEET = sys.argv[1] if len(sys.argv) > 1 else HERE / "out/human2/labelled_1/sheet_human2_60.csv"
rows = []
for r in csv.DictReader(open(SHEET, encoding="utf-8-sig", newline="")):
    i, idl, adl = r["id"].strip(), r["identity"].strip().upper(), r["admission"].strip().upper()
    assert i in key and idl in ID and adl in AD, r["id"]
    rows.append(dict(nodes[key[i]["build"], key[i]["name"]], id=i, group=key[i]["group"], pool=key[i]["pool"], h_id=idl, h_ad=adl, sec=r["seconds"].strip()))
assert len(rows) == len({r["id"] for r in rows}) == 60 == sum(i.startswith("B") for i in key)  # the key also holds the optional 16 (X ids)
MERGE = ("HOMONYM", "MIXED")
with open(HERE / "out/human2_labels.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["build", "node", "group", "group_pool", "identity_human2", "admission_human2", "seconds"])
    w.writerows(sorted((r["build"], r["node"], r["group"], r["pool"], r["h_id"], r["h_ad"], r["sec"]) for r in rows))
QS = (("admissible or not", lambda a, i: a == "SPC"), ("same or not", lambda a, i: i == "SAME"),
      ("merge or not", lambda a, i: i in MERGE), ("admission class", lambda a, i: a), ("six-way identity", lambda a, i: i))
print(f"human labels: identity {dict(collections.Counter(r['h_id'] for r in rows))}; admission {dict(collections.Counter(r['h_ad'] for r in rows))}")
print(f"seconds: total {sum(int(r['sec']) for r in rows if r['sec'].isdigit())}\n")
for m in ("opus", "deepseek", "gpt"):
    sub = [r for r in rows if r[f"identity_{m}"]]
    print(f"human vs {m} (n={len(sub)}): " + "; ".join(
        f"{q} {sum(f(r['h_ad'], r['h_id']) == f(r[f'admission_{m}'], r[f'identity_{m}']) for r in sub)} (kappa {kappa([(f(r['h_ad'], r['h_id']), f(r[f'admission_{m}'], r[f'identity_{m}'])) for r in sub])[1]:.2f})"
        for q, f in QS))
print("\nby group, human vs opus: n | admissible-or-not same | same-or-not same | merge-or-not same | human: violations, merges | opus: violations, merges")
for g in dict.fromkeys(r["group"] for r in rows):
    sub = [r for r in rows if r["group"] == g]
    c = lambda f: sum(f(r["h_ad"], r["h_id"]) == f(r["admission_opus"], r["identity_opus"]) for r in sub)
    print(f"  {g}: {len(sub)} | {c(QS[0][1])} | {c(QS[1][1])} | {c(QS[2][1])} | {sum(r['h_ad'] != 'SPC' for r in sub)}, {sum(r['h_id'] in MERGE for r in sub)}"
          f" | {sum(r['admission_opus'] != 'SPC' for r in sub)}, {sum(r['identity_opus'] in MERGE for r in sub)}")
print("\ndisagreements with opus on admissible-or-not or merge-or-not (id, build, node, group: human | opus | deepseek | gpt):")
for r in rows:
    if (r["h_ad"] == "SPC") != (r["admission_opus"] == "SPC") or (r["h_id"] in MERGE) != (r["identity_opus"] in MERGE):
        print(f"  {r['id']} {r['build']} {r['node']!r} [{r['group']}, type {r['builder_type']}, exact {r['context_exact']}]: {r['h_id']}/{r['h_ad']} | "
              + " | ".join(f"{r[f'identity_{m}'] or '-'}/{r[f'admission_{m}'] or '-'}" for m in ("opus", "deepseek", "gpt")))
both = collections.defaultdict(list)
for r in rows:
    if r["group"] == "in_both_graphs": both[r["node"].lower()].append((r["build"], r["h_id"], r["h_ad"]))
print("\nnames in both graphs (human labels per graph):", dict(both))
