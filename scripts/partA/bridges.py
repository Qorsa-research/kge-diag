"""KGE-DIAG Part A: list every cross-article node of a build with a surface triage. Zero model calls.
  python -X utf8 bridges.py <qwen|deepseek>     -> out/<build>/bridges.json
A node is cross-article when its source chunks come from two or more articles. The triage rule below was fixed
before any label existed; analysis.py scores it as the "rule gate" baseline.
"""
import json, pathlib, re, sys
import networkx as nx

HERE = pathlib.Path(__file__).parent
GENERIC_HINT = re.compile(r"^(the |a |an )|^(fans?|users?|customers?|players?|team|teams|league|coach|coaches|club|"
                          r"quarterback|quarterbacks|offense|defense|game|games|season|week|victory|win|loss|"
                          r"organization|company|group|media|officials?)$", re.I)


def index(build):
    import os
    return pathlib.Path(os.environ.get(f"KGE_{build.upper()}_IDX") or HERE / "out" / f"idx_sports50_{build}")


def snippets(name, texts, k=2, width=160):
    out = []
    for t in texts:
        for m in list(re.finditer(re.escape(name), t, re.I))[:k]:
            out.append(t[max(0, m.start() - width): m.end() + width].replace("\n", " "))
    return out


def triage(name, etype):
    words = name.split()
    if etype.upper() == "UNKNOWN" or (name[:1].islower() and len(words) > 1):
        return "ARTIFACT?"
    if GENERIC_HINT.search(name) or name[:1].islower():
        return "GENERIC?"
    if len(words) == 1:
        return "REVIEW"
    return "SAME?"


def rows(build):
    wd = index(build)
    g = nx.read_graphml(next(wd.glob("*.graphml")))
    chunks = json.loads((wd / "kv_store_text_chunks.json").read_text(encoding="utf-8"))
    out = []
    for n, a in g.nodes(data=True):
        by_doc = {}
        for c in a.get("source_id", "").split("<SEP>"):
            if c in chunks:
                by_doc.setdefault(chunks[c]["full_doc_id"], []).append(chunks[c]["content"])
        if len(by_doc) >= 2:
            out.append(dict(name=n, type=a.get("entity_type", ""), degree=g.degree(n), n_docs=len(by_doc),
                            triage=triage(n, a.get("entity_type", "")), description=a.get("description", "")[:400],
                            snippets={d: snippets(n, ts) for d, ts in by_doc.items()}))
    return out


if __name__ == "__main__":
    assert triage("ended with", "UNKNOWN") == "ARTIFACT?" and triage("fans", "x") == "GENERIC?" and triage("Miller", "person") == "REVIEW"
    r = rows(sys.argv[1])
    p = HERE / "out" / sys.argv[1] / "bridges.json"
    if "--check" in sys.argv:  # compare with the saved list instead of writing
        assert json.loads(p.read_text(encoding="utf-8")) == r, "differs from the saved list"
        print(sys.argv[1], len(r), "nodes: identical to the saved list")
    else:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
        print(sys.argv[1], len(r), "cross-article nodes")
