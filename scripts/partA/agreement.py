"""KGE-DIAG Part A: agreement between annotators on the review sample. Zero model calls.
  python -X utf8 agreement.py <labels_a.csv|silver> <labels_b.csv>     (files in out/human/; 'silver' = key.json's silver labels)
Prints raw agreement, Cohen's kappa and the confusion table, for identity and admission, full label set and binary
(SAME vs not, SPC vs not), over the ids both sides labelled; then the same per build."""
import collections, csv, json, pathlib, sys

H = pathlib.Path(__file__).parent / "out" / "human"
KEY = json.loads((H / "key.json").read_text(encoding="utf-8"))


def load(x):
    if x == "silver":
        return {i: v["silver"] for i, v in KEY.items()}
    return {r["id"].strip(): {"identity": r["identity"].strip(), "admission": r["admission"].strip()}
            for r in csv.DictReader(open(H / x, encoding="utf-8-sig"))}


def kappa(pairs):
    n = len(pairs)
    if not n:
        return float("nan"), float("nan")
    po = sum(a == b for a, b in pairs) / n
    ca, cb = collections.Counter(a for a, _ in pairs), collections.Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in ca) / n / n
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def report(a, b, ids, title):
    print(f"\n== {title} (n={len(ids)})")
    for field, pos in (("identity", "SAME"), ("admission", "SPC")):
        full = [(a[i][field], b[i][field]) for i in ids]
        po, k = kappa(full)
        pob, kb = kappa([(x == pos, y == pos) for x, y in full])
        print(f"{field}: raw {po:.3f} kappa {k:.3f} | binary {pos} vs not: raw {pob:.3f} kappa {kb:.3f}")
        print("  confusion (a -> b):", dict(sorted(collections.Counter(full).items())))


if __name__ == "__main__":
    assert abs(kappa([(1, 1), (0, 0), (1, 0), (0, 1)])[1]) < 1e-9 and kappa([(1, 1), (0, 0)])[1] == 1
    a, b = load(sys.argv[1]), load(sys.argv[2])
    ids = sorted(set(a) & set(b) & set(KEY))
    report(a, b, ids, f"{sys.argv[1]} vs {sys.argv[2]}")
    for build in ("qwen", "deepseek"):
        report(a, b, [i for i in ids if KEY[i]["build"] == build], build + " build")
