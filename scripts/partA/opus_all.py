"""KGE-DIAG Part A: merge the Opus annotator's labels over every cross-article node and report census rates.
Inputs: out/human/labels_opus.csv (100, ids from key.json) + out/human_all/labels_<k>.csv (741, ids from out/key_all.json).
Writes out/opus_all.jsonl and appends section 4 to RESULTS_A.md. Zero model calls. Run after analysis.py."""
import collections, csv, glob, json, pathlib, random
from analysis import wilson, pct, ci, load, TARGETS, B, SEED
from agreement import kappa

HERE = pathlib.Path(__file__).parent
ID, AD = ("SAME", "HOMONYM", "MIXED", "METONYMY", "GENERIC", "ARTIFACT"), ("SPC", "GEN", "ROLE", "CLS", "REF", "JNK", "UNS")
key, gpt, builds = load()
keyall = json.loads((HERE / "out/key_all.json").read_text(encoding="utf-8"))
opus = {}
for fn, k in [(HERE / "out/human/labels_opus.csv", key)] + [(pathlib.Path(p), keyall) for p in sorted(glob.glob(str(HERE / "out/human_all/labels_*.csv")))]:
    for r in csv.DictReader(open(fn, encoding="utf-8-sig")):
        i = r["id"].strip()
        lab = {"identity": r["identity"].strip(), "admission": r["admission"].strip(), "note": (r.get("note") or "").strip()}
        assert lab["identity"] in ID and lab["admission"] in AD, (fn.name, i, lab)
        bn = (k[i]["build"], k[i]["name"])
        assert bn not in opus, bn
        opus[bn] = lab
assert len(opus) == 841 and all(len(n) == sum(b == bb for bb, _ in opus) for b, (n, _) in builds.items())
with open(HERE / "out/opus_all.jsonl", "w", encoding="utf-8") as f:
    for (b, n), lab in sorted(opus.items()):
        f.write(json.dumps({"build": b, "name": n, "annotator": "claude-opus", **lab}, ensure_ascii=False) + "\n")

rng = random.Random(SEED)
out = ["\n## 4. Second-model census: Claude Opus labels on every cross-article node\n",
       "One blind Opus annotator pass per node (9 batches; instructions v1). No sampling, so the only interval is over articles "
       "(clustered bootstrap, node assigned to its lowest-numbered article) plus Wilson.\n",
       "| Build | Nodes | Target | Count | Rate | Wilson 95% | Article-clustered 95% | DeepSeek silver count |\n|---|---|---|---|---|---|---|---|"]
for b, (nodes, sil) in builds.items():
    home = {}
    for n, r in nodes.items():
        home.setdefault(min(r["snippets"]), []).append(n)
    arts = sorted(home)
    for t, f in TARGETS.items():
        k, n = sum(f(opus[(b, x)]) for x in nodes), len(nodes)
        boots = []
        for _ in range(B):
            pick = [x for a in rng.choices(arts, k=len(arts)) for x in home[a]]
            boots.append(sum(f(opus[(b, x)]) for x in pick) / len(pick))
        lo, hi = wilson(k, n)
        blo, bhi = ci(boots)
        out.append(f"| {b} | {n} | {t} | {k} | {pct(k / n)} | {pct(lo)}–{pct(hi)} | {pct(blo)}–{pct(bhi)} | {sum(f(sil[x]) for x in nodes)} |")
out.append("\nLabel counts (Opus):\n")
for b, (nodes, _) in builds.items():
    out.append(f"- {b}: identity {dict(collections.Counter(opus[(b, x)]['identity'] for x in nodes).most_common())}; "
               f"admission {dict(collections.Counter(opus[(b, x)]['admission'] for x in nodes).most_common())}")
out.append("\nAgreement, Opus vs DeepSeek silver, all nodes:\n")
out.append("| Build | n | SPC vs not: raw, κ | Admission κ | SAME vs not: raw, κ | Identity κ |\n|---|---|---|---|---|---|")
for b, (nodes, sil) in list(builds.items()):
    def row(field, pos):
        full = [(opus[(b, x)][field], sil[x][field]) for x in nodes]
        po, kf = kappa(full)
        pb, kb = kappa([(p == pos, q == pos) for p, q in full])
        return f"{pb:.3f}, {kb:.3f}", f"{kf:.3f}"
    a_bin, a_full = row("admission", "SPC")
    i_bin, i_full = row("identity", "SAME")
    out.append(f"| {b} | {len(nodes)} | {a_bin} | {a_full} | {i_bin} | {i_full} |")
new = [(gpt[i], opus[(v["build"], v["name"])]) for i, v in key.items() if not v.get("double")]
out.append(f"\nGPT vs Opus on the {len(new)} sampled nodes Opus had not labelled before: identity exact {sum(g['identity'] == o['identity'] for g, o in new)}, "
           f"SAME vs not {sum((g['identity'] == 'SAME') == (o['identity'] == 'SAME') for g, o in new)}, "
           f"SPC vs not {sum((g['admission'] == 'SPC') == (o['admission'] == 'SPC') for g, o in new)} of {len(new)}.")
p = HERE / "RESULTS_A.md"
s = p.read_text(encoding="utf-8").split("\n## 4. ")[0].rstrip("\n") + "\n"
p.write_text(s + "\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
