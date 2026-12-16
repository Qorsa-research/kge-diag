"""KGE-DIAG: regenerate every table and figure quoted in the paper from the released files.
  python reproduce.py            (standard library only; no model call, no key, no network)
Reads the CSV files in partA/. Every number the paper quotes is asserted at the end, so the
script fails if the files and the paper disagree. The two graphs are frozen, so rates are exact counts over all
cross-document nodes of each graph; no sampling interval applies to them."""
import collections, csv, math, pathlib, random, re, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
A = next(p for p in (HERE.parent / "partA", HERE / "release" / "partA") if (p / "nodes.csv").exists())
C = collections.Counter
N = list(csv.DictReader(open(A / "nodes.csv", encoding="utf-8")))
E = list(csv.DictReader(open(A / "extractions.csv", encoding="utf-8")))
BUILDS = ("qwen", "deepseek")
ID = ("SAME", "HOMONYM", "MIXED", "METONYMY", "GENERIC", "ARTIFACT")
AD = ("SPC", "GEN", "ROLE", "CLS", "REF", "JNK")
# Admission classes: CLS and JNK are malformed extraction outputs (not entity names); GEN, ROLE and REF violate
# only an instance-centric policy (a pipeline may want kind or role nodes).
FRAGMENT, KIND = {"CLS", "JNK"}, {"GEN", "ROLE", "REF"}
MERGE = {"HOMONYM", "MIXED"}
ABSTRACT = {"unknown", "event", "concept", "method", "data"}
norm = lambda s: re.sub(r"\s+", " ", s.strip().strip("\"'`").strip()).casefold()
pct = lambda k, n: f"{k} of {n} ({100 * k / n:.1f}%)" if n else "0 of 0"
F = {}  # every figure the paper quotes


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = C(a for a, _ in pairs), C(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in ca) / n / n
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def agree(rows, x, y):
    """(n, agreements and kappa on: specific entity or not, same or not, six-way identity)."""
    out = [len(rows)]
    for pairs in ([(r["admission_" + x] == "SPC", r["admission_" + y] == "SPC") for r in rows],
                  [(r["identity_" + x] == "SAME", r["identity_" + y] == "SAME") for r in rows],
                  [(r["identity_" + x], r["identity_" + y]) for r in rows]):
        po, k = kappa(pairs)
        out += [round(po * len(rows)), round(k, 2)]
    return out


def auroc(pos, neg):
    return sum((p > q) + 0.5 * (p == q) for p in pos for q in neg) / (len(pos) * len(neg))


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def main():
    B = {b: [r for r in N if r["build"] == b] for b in BUILDS}
    print("# KGE-DIAG: tables regenerated from the released files\n")
    print("## 1. Counts per graph (all cross-document nodes; Opus labels, DeepSeek labels in brackets)\n")
    print("| Graph | Nodes | Clause fragment or junk | Kind, role or reference | Any admission violation | Not the same referent | Two entities merged |\n|---|---|---|---|---|---|---|")
    for b, rows in B.items():
        cell = lambda f: f"{sum(f(r, 'opus') for r in rows)} [{sum(f(r, 'deepseek') for r in rows)}]"
        print(f"| {b} | {len(rows)} | " + " | ".join(cell(f) for f in (
            lambda r, a: r["admission_" + a] in FRAGMENT, lambda r, a: r["admission_" + a] in KIND,
            lambda r, a: r["admission_" + a] != "SPC", lambda r, a: r["identity_" + a] != "SAME",
            lambda r, a: r["identity_" + a] in MERGE)) + " |")
        for a in ("opus", "deepseek"):
            F[b, a] = (sum(r["admission_" + a] in FRAGMENT for r in rows), sum(r["admission_" + a] in KIND for r in rows),
                       sum(r["identity_" + a] != "SAME" for r in rows), sum(r["identity_" + a] in MERGE for r in rows))

    print("\n## 2. Admission by the step that created the node (Opus labels)\n")
    print("| Graph | Created by | Nodes | Clause fragment or junk | Kind, role or reference | Admissible |\n|---|---|---|---|---|---|")
    for b, rows in B.items():
        for path in ("relation-only", "entity"):
            sub = [r for r in rows if r["creation_path"] == path]
            t = (len(sub), sum(r["admission_opus"] in FRAGMENT for r in sub), sum(r["admission_opus"] in KIND for r in sub))
            F[b, path] = t
            print(f"| {b} | {path} | {t[0]} | {t[1]} | {t[2]} | {t[0] - t[1] - t[2]} |")
    gen = [r for r in B["qwen"] if r["creation_path"] == "entity" and r["admission_opus"] != "SPC"]
    F["abstract typed entity-step violations"] = (sum(r["builder_type"].lower() in ABSTRACT for r in gen), len(gen))
    print(f"\nEntity-step violations carrying an abstract builder type (event, concept, method, data): {pct(*F['abstract typed entity-step violations'])}")

    print("\n## 3. Identity by admission (Opus labels): the two questions overlap\n")
    for b, rows in B.items():
        t = C((r["identity_opus"], r["admission_opus"]) for r in rows)
        print(f"{b}:\n\n| Identity | " + " | ".join(AD) + " |\n|" + "---|" * (len(AD) + 1))
        for i in ID:
            print(f"| {i} | " + " | ".join(str(t[i, a]) for a in AD) + " |")
        spc = [r for r in rows if r["admission_opus"] == "SPC"]
        F[b, "among admissible"] = (len(spc), sum(r["identity_opus"] in MERGE for r in spc), sum(r["identity_opus"] == "METONYMY" for r in spc))
        print(f"\nAmong the {len(spc)} admissible nodes: two entities merged {pct(F[b, 'among admissible'][1], len(spc))}; "
              f"metonymy (related but distinct referents) {pct(F[b, 'among admissible'][2], len(spc))}.\n")
    q = B["qwen"]
    F["GENERIC that are kinds"] = (sum(r["identity_opus"] == "GENERIC" and r["admission_opus"] in KIND for r in q), sum(r["identity_opus"] == "GENERIC" for r in q))
    F["ARTIFACT that are fragments"] = (sum(r["identity_opus"] == "ARTIFACT" and r["admission_opus"] in FRAGMENT for r in q), sum(r["identity_opus"] == "ARTIFACT" for r in q))

    print("## 4. Agreement (n; then agreements and Cohen's kappa for: specific entity or not, same referent or not, six-way identity)\n")
    print("| Pair | Nodes | n | Entity or not | Same or not | Six-way identity |\n|---|---|---|---|---|---|")
    def line(name, scope, rows, x, y):
        if not rows:
            return
        n, a1, k1, a2, k2, a3, k3 = agree(rows, x, y)
        F[name, scope] = (n, a1, k1, a2, k2, a3, k3)
        print(f"| {name} | {scope} | {n} | {a1}, κ {k1} | {a2}, κ {k2} | {a3}, κ {k3} |")
    for b, rows in B.items():
        line("Opus vs DeepSeek", b, rows, "opus", "deepseek")
        for flag, lab in (("1", "exact context"), ("0", "approximate context")):
            line("Opus vs DeepSeek", f"{b}, {lab}", [r for r in rows if r["context_exact"] == flag], "opus", "deepseek")
    S = [r for r in N if r["identity_gpt"]]
    line("GPT vs Opus", "sample", S, "gpt", "opus")
    for flag, lab in (("1", "exact context"), ("0", "approximate context")):
        line("GPT vs Opus", f"sample, {lab}", [r for r in S if r["context_exact"] == flag], "gpt", "opus")
    H = [r for r in N if r["identity_human"]]
    for y in ("opus", "gpt", "deepseek"):
        line(f"Human vs {y}", "first check", H, "human", y)
    for flag, lab in (("1", "exact"), ("0", "approximate")):
        sub = [r for r in B["qwen"] if r["context_exact"] == flag]
        F["merges", lab] = (sum(r["identity_opus"] in MERGE for r in sub), len(sub))
    print(f"\nMerges found on the qwen graph: exact context {pct(*F['merges', 'exact'])}; approximate context {pct(*F['merges', 'approximate'])}.")
    homs = [r for r in S if r["identity_deepseek"] == "HOMONYM"]
    F["DeepSeek HOMONYM kept by GPT"] = (sum(r["identity_gpt"] == "HOMONYM" for r in homs), len(homs))

    print("\n## 5. Stratified sample, GPT labels weighted to each graph (interval: weighted Wilson bounds per sampled stratum)\n")
    for b in BUILDS:
        strata = collections.defaultdict(list)
        for r in S:
            if r["build"] == b:
                strata[r["stratum"]].append(r)
        tot = sum(int(v[0]["stratum_N"]) for v in strata.values())
        assert tot == len(B[b])
        def est(bound=None):
            x = 0
            for v in strata.values():
                k, n, Nh = sum(r["identity_gpt"] in MERGE for r in v), len(v), int(v[0]["stratum_N"])
                x += Nh / tot * (k / n if bound is None or n == Nh else wilson(k, n)[bound])
            return 100 * x
        F[b, "gpt merge weighted"] = round(est(), 1)
        print(f"- {b}: two entities merged {est():.1f}% ({est(0):.1f} to {est(1):.1f})")

    print("\n## 6. Names that are cross-document nodes in both graphs\n")
    by = {b: collections.defaultdict(list) for b in BUILDS}
    for r in N:
        by[r["build"]][norm(r["node"])].append(r)
    both = sorted(set(by["qwen"]) & set(by["deepseek"]))
    sh = {b: [r for k in both for r in by[b][k]] for b in BUILDS}
    only = [r for k in set(by["qwen"]) - set(both) for r in by["qwen"][k]]
    F["shared"] = (len(both), sum(r["admission_opus"] != "SPC" for b in BUILDS for r in sh[b]),
                   sum(by["qwen"][k][0]["identity_opus"] == by["deepseek"][k][0]["identity_opus"] for k in both))
    F["qwen-only"] = (len(only), sum(r["admission_opus"] != "SPC" for r in only))
    emitted = {b: {norm(e["entity_name"]) for e in E if e["build"] == b} for b in BUILDS}
    bad = [r for r in B["qwen"] if r["admission_opus"] != "SPC"]
    good = [r for r in B["qwen"] if r["admission_opus"] == "SPC"]
    F["violating names DeepSeek also emitted"] = (sum(norm(r["node"]) in emitted["deepseek"] for r in bad), len(bad))
    F["admissible names DeepSeek also emitted"] = (sum(norm(r["node"]) in emitted["deepseek"] for r in good), len(good))
    per = {b: collections.defaultdict(set) for b in BUILDS}
    for e in E:
        per[e["build"]][e["article_id"]].add(norm(e["entity_name"]))
    F["names per article"] = tuple(round(sum(len(v) for v in per[b].values()) / 50, 1) for b in BUILDS)
    print(f"- {F['shared'][0]} names are cross-document nodes in both graphs; admission violations among them: {F['shared'][1]}; "
          f"same identity label in both graphs: {F['shared'][2]}.")
    print(f"- Nodes only the qwen graph has: {F['qwen-only'][0]}, of which admission violations {pct(F['qwen-only'][1], F['qwen-only'][0])}.")
    print(f"- Of the qwen graph's violating node names, DeepSeek emitted {pct(*F['violating names DeepSeek also emitted'])} as an entity anywhere; "
          f"of its admissible names, {pct(*F['admissible names DeepSeek also emitted'])}.")
    print(f"- Distinct entity names emitted per article: qwen {F['names per article'][0]}, deepseek {F['names per article'][1]}.")

    print("\n## 7. Exploratory detectors of admission violations (qwen graph)\n")
    sq = [r for r in S if r["build"] == "qwen"]
    for name, rows, lab in (("all nodes, Opus labels", q, "opus"), ("sampled nodes, GPT labels", sq, "gpt")):
        pos = lambda r: r["admission_" + lab] != "SPC"
        for rule, flag in (("builder type (fallback or abstract; chosen after labelling)", lambda r: r["builder_type"].lower() in ABSTRACT),
                           ("surface rule (fixed before labelling)", lambda r: r["surface_rule"] in ("GENERIC", "ARTIFACT"))):
            fl = [r for r in rows if flag(r)]
            F[rule[:7], lab] = (sum(map(pos, fl)), len(fl), sum(map(pos, rows)))
            print(f"- {rule}; {name}: {F[rule[:7], lab][0]} of {len(fl)} flags correct; finds {F[rule[:7], lab][0]} of {F[rule[:7], lab][2]}.")
    for col in ("degree", "n_articles"):
        for lab, pos in (("admission", lambda r: r["admission_gpt"] != "SPC"), ("identity", lambda r: r["identity_gpt"] != "SAME")):
            F["auroc", col, lab] = round(auroc([int(r[col]) for r in sq if pos(r)], [int(r[col]) for r in sq if not pos(r)]), 2)
            print(f"- AUROC of {col} for {lab} on the {len(sq)} sampled nodes (GPT labels): {F['auroc', col, lab]:.2f}")

    print("\n## 8. Opus relabel with the builder's type hidden (139 type-flagged and 139 other qwen nodes)\n")
    T = list(csv.DictReader(open(A / "typeblind_relabel.csv", encoding="utf-8")))
    viol = lambda r, col: r[col] != "SPC"
    fl = [r for r in T if r["type_flagged"] == "1"]
    F["typeblind"] = (len(T), sum(viol(r, "admission_opus") == viol(r, "admission_opus_typehidden") for r in T),
                      sum(viol(r, "admission_opus_typehidden") for r in fl), len(fl),
                      sum(viol(r, "admission_opus") != viol(r, "admission_opus_typehidden") for r in T if r["type_flagged"] == "0"))
    print(f"- Admissible-or-not is the same in both passes for {F['typeblind'][1]} of {F['typeblind'][0]} nodes; "
          f"{F['typeblind'][4]} changes among the nodes the type rule does not flag.")
    print(f"- Against the type-hidden labels the type rule is correct for {F['typeblind'][2]} of {F['typeblind'][3]} flags.")

    print("\n## 9. Second human check: 60 targeted nodes, builder's type hidden (counts per group, not rates)\n")
    byname = {(r["build"], r["node"]): r for r in N}
    H2 = [dict(byname[r["build"], r["node"]], **r) for r in csv.DictReader(open(A / "human_check2.csv", encoding="utf-8"))]
    adm = lambda r, m: r["admission_" + m] == "SPC"
    mrg = lambda r, m: r["identity_" + m] in MERGE
    print("| Group | Nodes | Pool | Admissible-or-not same as Opus | Merge-or-not same as Opus | Violations: human, Opus | Merges: human, Opus |\n|---|---|---|---|---|---|---|")
    G = {}
    for g in dict.fromkeys(r["group"] for r in H2):
        sub = [r for r in H2 if r["group"] == g]
        G[g] = (len(sub), sum(adm(r, "human2") == adm(r, "opus") for r in sub), sum(mrg(r, "human2") == mrg(r, "opus") for r in sub),
                sum(not adm(r, "human2") for r in sub), sum(not adm(r, "opus") for r in sub), sum(mrg(r, "human2") for r in sub), sum(mrg(r, "opus") for r in sub))
        print(f"| {g} | {G[g][0]} | {sub[0]['group_pool']} | {G[g][1]} | {G[g][2]} | {G[g][3]}, {G[g][4]} | {G[g][5]}, {G[g][6]} |")
    for m in ("opus", "deepseek", "gpt"):
        sub = [r for r in H2 if r["identity_" + m]]
        F["human2", m] = (len(sub), sum(adm(r, "human2") == adm(r, m) for r in sub), sum(mrg(r, "human2") == mrg(r, m) for r in sub),
                          round(kappa([(mrg(r, "human2"), mrg(r, m)) for r in sub])[1], 2), sum(r["identity_human2"] == r["identity_" + m] for r in sub))
        print(f"\n- Human vs {m} (n={F['human2', m][0]}): admissible-or-not same {F['human2', m][1]}; merge-or-not same {F['human2', m][2]} "
              f"(κ {F['human2', m][3]}); six-way identity same {F['human2', m][4]}.")
    F["human2 merges"] = (G["merge_flagged"][5], G["merge_flagged"][6], sum(mrg(r, "human2") and mrg(r, "opus") for r in H2))
    both = C(r["node"].casefold() for r in H2 if r["group"] == "in_both_graphs")
    F["human2 both"] = (len(both), sum(len({(r["identity_human2"], r["admission_human2"]) for r in H2 if r["node"].casefold() == nm}) == 1 for nm in both))
    print(f"- Names labelled in both graphs: {F['human2 both'][0]}; given the same labels in both: {F['human2 both'][1]}.")
    secs = sorted(int(r["seconds"]) for r in H2)
    F["human2 seconds"] = (secs[29] + secs[30]) / 2
    print(f"- Median seconds per node: {F['human2 seconds']:g}.")

    print("\n## 10. Whole graphs (the other sections cover cross-document nodes only)\n")
    for r in csv.DictReader(open(A / "graphs.csv", encoding="utf-8")):
        F["graph", r["build"]] = (int(r["nodes"]), int(r["edges"]), int(r["fallback_type_nodes"]), sum(1 for x in N if x["build"] == r["build"]))
        print(f"- {r['build']}: {r['nodes']} nodes, {r['edges']} edges, {r['fallback_type_nodes']} nodes with the builder's fallback type; "
              f"{F['graph', r['build']][3]} cross-document nodes.")
    hs = sorted(int(r["human_seconds"]) for r in N if r["human_seconds"])
    F["human1 seconds"] = (hs[14] + hs[15]) / 2
    print(f"- First human check, median seconds per node: {F['human1 seconds']:g}.")

    print("\n## 11. Relation records behind the nodes made only by the relation step (qwen graph)\n")
    R = list(csv.DictReader(open(A / "relations.csv", encoding="utf-8")))
    ro = {norm(r["node"]): r for r in q if r["creation_path"] == "relation-only"}
    assert all(r["builder_type"] == "UNKNOWN" for r in ro.values()) and not set(ro) & emitted["qwen"]
    P = [r for r in R if r["build"] == "qwen" and r["parsed_as_relation"] == "1"]
    tgt = [r for r in P if norm(r["target"]) in ro]
    frag = [r for r in tgt if ro[norm(r["target"])]["admission_opus"] in FRAGMENT]
    F["relation-only trace"] = (len(ro), len({norm(r["target"]) for r in tgt}), sum(norm(r["source"]) in ro for r in P), len(tgt),
                                len(frag), sum(r["field4_is_entity_record"] == "1" for r in frag), sum(r["source_is_entity_record"] == "1" for r in frag))
    F["fragment records, source and next field both entity names"] = sum(r["source_is_entity_record"] == "1" and r["field4_is_entity_record"] == "1" for r in frag)
    t = F["relation-only trace"]
    print(f"- All {t[0]} nodes have the builder's fallback type and no entity record. {t[1]} of them are the target of a parsed relation "
          f"record ({t[3]} records in all); they are the source of {t[2]}.")
    print(f"- Behind the {sum(r['admission_opus'] in FRAGMENT for r in ro.values())} clause-fragment or junk nodes: {t[4]} relation records. "
          f"The source is an emitted entity name in {t[6]}; the keywords field (the one after the target) is one in {t[5]}; "
          f"both in {F['fragment records, source and next field both entity names']}.")
    pf = [r for r in tgt if norm(r["target"]) == "plays for"]
    F["plays for"] = (len(pf), len({r["article_id"] for r in pf}), sum(r["field4_is_entity_record"] == "1" for r in pf))
    print(f"- Example, \"plays for\": target of {F['plays for'][0]} records in {F['plays for'][1]} articles; the keywords field is an emitted entity name in {F['plays for'][2]}.")
    for b in BUILDS:
        pb = [r for r in R if r["build"] == b]
        ok = [r for r in pb if r["parsed_as_relation"] == "1"]
        F["relations", b] = (len(pb), len(ok), sum(r["target_is_entity_record"] == "0" for r in ok), sum(r["source_is_entity_record"] == "0" for r in ok))
        print(f"- {b}, whole graph: {F['relations', b][0]} relation records, {F['relations', b][1]} parsed with five fields "
              f"(the builder uses no other; {F['relations', b][0] - F['relations', b][1]} are left out of the comparison); "
              f"target matches no emitted entity name in {pct(F['relations', b][2], F['relations', b][1])}, source in {pct(F['relations', b][3], F['relations', b][1])}.")

    print("\n## 12. \"Created only as a relation endpoint\" used as a filter (qwen graph, Opus labels)\n")
    fl = [r for r in q if r["creation_path"] == "relation-only"]
    viol = [r for r in q if r["admission_opus"] != "SPC"]
    fj = [r for r in q if r["admission_opus"] in FRAGMENT]
    F["relation-only filter"] = (len(fl), sum(r["admission_opus"] != "SPC" for r in fl), sum(r["admission_opus"] in FRAGMENT for r in fl), len(fj), len(viol))
    t = F["relation-only filter"]
    print(f"- Flags {t[0]} nodes; {t[1]} are violations and {t[0] - t[1]} is admissible. It catches {pct(t[2], t[3])} of the clause-fragment or junk "
          f"nodes and {pct(t[1], t[4])} of all violations.")

    print("\n## 13. Identity among nodes that both annotators call admissible (merge = HOMONYM or MIXED)\n")
    print("| Pair | Nodes | Both admissible | Same-or-not agreed | Merges: first, second, both | Metonymy: first, second, both |\n|---|---|---|---|---|---|")
    def ident(name, rows, x, y):
        sub_ = [r for r in rows if r["admission_" + x] == "SPC" and r["admission_" + y] == "SPC"]
        m = lambda r, a: r["identity_" + a] in MERGE
        me = lambda r, a: r["identity_" + a] == "METONYMY"
        F["both admissible", name] = (len(rows), len(sub_), sum((r["identity_" + x] == "SAME") == (r["identity_" + y] == "SAME") for r in sub_),
                                      sum(m(r, x) for r in sub_), sum(m(r, y) for r in sub_), sum(m(r, x) and m(r, y) for r in sub_),
                                      sum(me(r, x) for r in sub_), sum(me(r, y) for r in sub_), sum(me(r, x) and me(r, y) for r in sub_))
        t = F["both admissible", name]
        print(f"| {name} | {t[0]} | {t[1]} | {t[2]} | {t[3]}, {t[4]}, {t[5]} | {t[6]}, {t[7]}, {t[8]} |")
    for b in BUILDS:
        ident(f"Opus, DeepSeek ({b})", B[b], "opus", "deepseek")
    ident("Opus, GPT (sample)", S, "opus", "gpt")
    ident("Human, Opus (first check)", H, "human", "opus")
    ident("Human, Opus (second check)", H2, "human2", "opus")
    ident("Human, DeepSeek (second check)", H2, "human2", "deepseek")

    print("\n## 14. Identity among admissible nodes, with and without metonymy (Opus labels)\n")
    for b in BUILDS:
        n_, mg, mt = F[b, "among admissible"]
        F[b, "merge or metonymy"] = (mg + mt, n_)
        print(f"- {b}: merges {pct(mg, n_)}; merges or metonymy {pct(mg + mt, n_)}.")

    print("\n## 15. Human seconds per node, by the human's own labels (median, n)\n")
    med = lambda v: (sorted(v)[(len(v) - 1) // 2] + sorted(v)[len(v) // 2]) / 2
    def kind(ad, idn):
        return "admission violation" if ad != "SPC" else "admissible, same referent" if idn == "SAME" else "admissible, not the same referent"
    for name, rows in (("first check", [(kind(r["admission_human"], r["identity_human"]), int(r["human_seconds"])) for r in H]),
                       ("second check", [(kind(r["admission_human2"], r["identity_human2"]), int(r["seconds"])) for r in H2])):
        for k in ("admission violation", "admissible, same referent", "admissible, not the same referent"):
            v = [x for kk, x in rows if kk == k]
            F["seconds", name, k] = (med(v), len(v))
            print(f"- {name}, {k}: {med(v):g} s (n={len(v)})")

    # ---------- the paper's numbers ----------
    assert F["graph", "qwen"] == (3574, 3007, 697, 529) and F["graph", "deepseek"] == (1657, 1846, 8, 312) and F["human1 seconds"] == 35
    assert F["human2", "opus"] == (60, 60, 57, 0.7, 53) and F["human2", "deepseek"][:4] == (60, 59, 54, 0.57)
    assert F["human2 merges"] == (6, 5, 4) and F["human2 both"] == (3, 3) and F["human2 seconds"] == 10
    assert G["relation_only"] == (12, 12, 12, 12, 12, 0, 0) and G["generic_abstract_type"][3:5] == (10, 10) and G["generic_other_type"][3:5] == (4, 4)
    assert all(G[g][3:5] == (0, 0) for g in ("abstract_type_admissible", "approx_context_clean_qwen", "approx_context_clean_deepseek"))
    assert F["typeblind"] == (278, 275, 120, 139, 0)
    assert (len(B["qwen"]), len(B["deepseek"]), len(S), len(H)) == (529, 312, 145, 30)
    assert F["qwen", "opus"] == (43, 98, 174, 21) and F["deepseek", "opus"] == (0, 0, 9, 5)
    assert F["qwen", "deepseek"] == (32, 107, 155, 25) and F["deepseek", "deepseek"] == (0, 1, 8, 6)
    assert F["qwen", "relation-only"] == (44, 40, 3) and F["qwen", "entity"] == (485, 3, 95) and F["deepseek", "entity"] == (312, 0, 0)
    assert F["abstract typed entity-step violations"] == (80, 98)
    assert F["qwen", "among admissible"] == (388, 20, 16) and F["deepseek", "among admissible"] == (312, 5, 4)
    assert F["GENERIC that are kinds"] == (94, 94) and F["ARTIFACT that are fragments"] == (42, 43)
    assert F["Opus vs DeepSeek", "qwen"] == (529, 523, 0.97, 496, 0.85, 449, 0.69)
    assert F["Opus vs DeepSeek", "qwen, approximate context"] == (111, 110, 0.98, 107, 0.93, 77, 0.56)
    assert F["GPT vs Opus", "sample"] == (145, 145, 1.0, 144, 0.99, 142, 0.97)
    assert F["Human vs opus", "first check"] == F["Human vs gpt", "first check"] == (30, 29, 0.93, 28, 0.87, 28, 0.91)
    assert F["Human vs deepseek", "first check"] == (30, 30, 1.0, 25, 0.67, 19, 0.52)
    assert F["merges", "exact"] == (19, 418) and F["merges", "approximate"] == (2, 111)
    assert F["DeepSeek HOMONYM kept by GPT"] == (9, 30) and (F["qwen", "gpt merge weighted"], F["deepseek", "gpt merge weighted"]) == (2.1, 0.6)
    assert F["shared"] == (249, 0, 245) and F["qwen-only"] == (280, 141)
    assert F["violating names DeepSeek also emitted"] == (4, 141) and F["admissible names DeepSeek also emitted"] == (313, 388)
    assert F["names per article"] == (72.2, 42.1)
    assert F["builder", "opus"] == (123, 139, 141) and F["builder", "gpt"] == (40, 42, 42) and F["surface", "gpt"] == (22, 23, 42)
    assert (F["auroc", "degree", "admission"], F["auroc", "degree", "identity"], F["auroc", "n_articles", "admission"], F["auroc", "n_articles", "identity"]) == (0.51, 0.5, 0.57, 0.62)
    assert len(E) == 7313 and len(R) == 5748 and F["fragment records, source and next field both entity names"] == 129
    assert F["relation-only trace"] == (44, 44, 0, 219, 207, 131, 202) and F["plays for"] == (25, 4, 25)
    assert F["Opus vs DeepSeek", "deepseek"][:2] == (312, 311) and F["Opus vs DeepSeek", "qwen, exact context"][-1] == 0.72
    assert F["relations", "qwen"] == (3449, 3228, 1152, 37) and F["relations", "deepseek"] == (2299, 2299, 7, 3)
    assert F["relation-only filter"] == (44, 43, 40, 43, 141)
    assert F["both admissible", "Opus, DeepSeek (qwen)"] == (529, 386, 364, 19, 18, 12, 16, 3, 1)
    assert F["both admissible", "Opus, DeepSeek (deepseek)"][:6] == (312, 311, 303, 5, 6, 2)
    assert F["both admissible", "Opus, GPT (sample)"][:6] == (145, 103, 102, 14, 13, 13)
    assert F["both admissible", "Human, Opus (first check)"][:6] == (30, 19, 19, 3, 3, 3)
    assert F["both admissible", "Human, Opus (second check)"][:6] == (60, 32, 30, 6, 5, 4)
    assert F["qwen", "merge or metonymy"] == (36, 388) and F["deepseek", "merge or metonymy"] == (9, 312)
    assert [F["seconds", "first check", k] for k in ("admission violation", "admissible, same referent", "admissible, not the same referent")] == [(40, 11), (20, 12), (40, 7)]
    assert [F["seconds", "second check", k] for k in ("admission violation", "admissible, same referent", "admissible, not the same referent")] == [(7.5, 28), (10, 25), (10, 7)]
    print("\nAll figures quoted in the paper match the released files.")


if __name__ == "__main__":
    main()
