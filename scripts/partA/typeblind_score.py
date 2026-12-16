"""KGE-DIAG Part A: compare the type-hidden Opus relabel with the original Opus labels (builder type shown).
  python -X utf8 typeblind_score.py        Zero model calls. Inputs: out/typeblind/labels_<k>.csv, out/typeblind_key.json, out/opus_all.jsonl.
Writes out/typeblind_labels.csv (node, type_flagged, both label sets) for the release."""
import collections, csv, glob, json, pathlib
from agreement import kappa

HERE = pathlib.Path(__file__).parent
ID, AD = ("SAME", "HOMONYM", "MIXED", "METONYMY", "GENERIC", "ARTIFACT"), ("SPC", "GEN", "ROLE", "CLS", "REF", "JNK", "UNS")
key = json.loads((HERE / "out/typeblind_key.json").read_text(encoding="utf-8"))
orig = {r["name"]: r for r in map(json.loads, open(HERE / "out/opus_all.jsonl", encoding="utf-8")) if r["build"] == "qwen"}
new = {}
for fn in sorted(glob.glob(str(HERE / "out/typeblind/labels_*.csv"))):
    for r in csv.DictReader(open(fn, encoding="utf-8-sig")):
        i = r["id"].strip()
        assert i in key and i not in new and r["identity"].strip() in ID and r["admission"].strip() in AD, (fn, r)
        new[i] = (r["identity"].strip(), r["admission"].strip())
assert set(new) == set(key), sorted(set(key) - set(new))[:5]
rows = [(v["name"], v["type_flagged"], orig[v["name"]]["identity"], orig[v["name"]]["admission"], *new[i]) for i, v in sorted(key.items())]
with open(HERE / "out/typeblind_labels.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["node", "type_flagged", "identity_opus", "admission_opus", "identity_opus_typehidden", "admission_opus_typehidden"])
    w.writerows((n, int(fl), *rest) for n, fl, *rest in rows)
for name, sub in (("all", rows), ("type-flagged", [r for r in rows if r[1]]), ("not flagged", [r for r in rows if not r[1]])):
    n = len(sub)
    a = sum((r[3] == "SPC") == (r[5] == "SPC") for r in sub)
    print(f"{name}: n={n}; admissible-or-not same in both passes {a} (kappa {kappa([(r[3] == 'SPC', r[5] == 'SPC') for r in sub])[1]:.2f}); "
          f"admission class same {sum(r[3] == r[5] for r in sub)}; same-or-not same {sum((r[2] == 'SAME') == (r[4] == 'SAME') for r in sub)}; "
          f"violations: type shown {sum(r[3] != 'SPC' for r in sub)}, type hidden {sum(r[5] != 'SPC' for r in sub)}")
fl = [r for r in rows if r[1]]
print("flips among type-flagged:", collections.Counter((r[3], r[5]) for r in fl if (r[3] == "SPC") != (r[5] == "SPC")))
print("flips among not flagged:", collections.Counter((r[3], r[5]) for r in rows if not r[1] and (r[3] == "SPC") != (r[5] == "SPC")))
print(f"type rule against type-hidden labels (these 278 nodes): {sum(r[5] != 'SPC' for r in fl)} of {len(fl)} flags correct; "
      f"finds {sum(r[5] != 'SPC' for r in fl)} of {sum(r[5] != 'SPC' for r in rows)} violations in the 278")
print([(r[0], r[3], r[5]) for r in rows if (r[3] == "SPC") != (r[5] == "SPC")])
