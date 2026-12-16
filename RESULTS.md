# KGE-DIAG: tables regenerated from the released files

## 1. Counts per graph (all cross-document nodes; Opus labels, DeepSeek labels in brackets)

| Graph | Nodes | Clause fragment or junk | Kind, role or reference | Any admission violation | Not the same referent | Two entities merged |
|---|---|---|---|---|---|---|
| qwen | 529 | 43 [32] | 98 [107] | 141 [139] | 174 [155] | 21 [25] |
| deepseek | 312 | 0 [0] | 0 [1] | 0 [1] | 9 [8] | 5 [6] |

## 2. Admission by the step that created the node (Opus labels)

| Graph | Created by | Nodes | Clause fragment or junk | Kind, role or reference | Admissible |
|---|---|---|---|---|---|
| qwen | relation-only | 44 | 40 | 3 | 1 |
| qwen | entity | 485 | 3 | 95 | 387 |
| deepseek | relation-only | 0 | 0 | 0 | 0 |
| deepseek | entity | 312 | 0 | 0 | 312 |

Entity-step violations carrying an abstract builder type (event, concept, method, data): 80 of 98 (81.6%)

## 3. Identity by admission (Opus labels): the two questions overlap

qwen:

| Identity | SPC | GEN | ROLE | CLS | REF | JNK |
|---|---|---|---|---|---|---|
| SAME | 352 | 3 | 0 | 0 | 0 | 0 |
| HOMONYM | 12 | 0 | 0 | 0 | 0 | 0 |
| MIXED | 8 | 0 | 0 | 0 | 0 | 1 |
| METONYMY | 16 | 0 | 0 | 0 | 0 | 0 |
| GENERIC | 0 | 91 | 1 | 0 | 2 | 0 |
| ARTIFACT | 0 | 1 | 0 | 40 | 0 | 2 |

Among the 388 admissible nodes: two entities merged 20 of 388 (5.2%); metonymy (related but distinct referents) 16 of 388 (4.1%).

deepseek:

| Identity | SPC | GEN | ROLE | CLS | REF | JNK |
|---|---|---|---|---|---|---|
| SAME | 303 | 0 | 0 | 0 | 0 | 0 |
| HOMONYM | 3 | 0 | 0 | 0 | 0 | 0 |
| MIXED | 2 | 0 | 0 | 0 | 0 | 0 |
| METONYMY | 4 | 0 | 0 | 0 | 0 | 0 |
| GENERIC | 0 | 0 | 0 | 0 | 0 | 0 |
| ARTIFACT | 0 | 0 | 0 | 0 | 0 | 0 |

Among the 312 admissible nodes: two entities merged 5 of 312 (1.6%); metonymy (related but distinct referents) 4 of 312 (1.3%).

## 4. Agreement (n; then agreements and Cohen's kappa for: specific entity or not, same referent or not, six-way identity)

| Pair | Nodes | n | Entity or not | Same or not | Six-way identity |
|---|---|---|---|---|---|
| Opus vs DeepSeek | qwen | 529 | 523, κ 0.97 | 496, κ 0.85 | 449, κ 0.69 |
| Opus vs DeepSeek | qwen, exact context | 418 | 413, κ 0.96 | 389, κ 0.81 | 372, κ 0.72 |
| Opus vs DeepSeek | qwen, approximate context | 111 | 110, κ 0.98 | 107, κ 0.93 | 77, κ 0.56 |
| Opus vs DeepSeek | deepseek | 312 | 311, κ 0.0 | 303, κ 0.46 | 302, κ 0.4 |
| Opus vs DeepSeek | deepseek, exact context | 248 | 247, κ 0.0 | 243, κ 0.61 | 242, κ 0.53 |
| Opus vs DeepSeek | deepseek, approximate context | 64 | 64, κ nan | 60, κ 0.0 | 60, κ 0.0 |
| GPT vs Opus | sample | 145 | 145, κ 1.0 | 144, κ 0.99 | 142, κ 0.97 |
| GPT vs Opus | sample, exact context | 105 | 105, κ 1.0 | 104, κ 0.98 | 103, κ 0.97 |
| GPT vs Opus | sample, approximate context | 40 | 40, κ 1.0 | 40, κ 1.0 | 39, κ 0.96 |
| Human vs opus | first check | 30 | 29, κ 0.93 | 28, κ 0.87 | 28, κ 0.91 |
| Human vs gpt | first check | 30 | 29, κ 0.93 | 28, κ 0.87 | 28, κ 0.91 |
| Human vs deepseek | first check | 30 | 30, κ 1.0 | 25, κ 0.67 | 19, κ 0.52 |

Merges found on the qwen graph: exact context 19 of 418 (4.5%); approximate context 2 of 111 (1.8%).

## 5. Stratified sample, GPT labels weighted to each graph (interval: weighted Wilson bounds per sampled stratum)

- qwen: two entities merged 2.1% (2.1 to 13.1)
- deepseek: two entities merged 0.6% (0.6 to 8.5)

## 6. Names that are cross-document nodes in both graphs

- 249 names are cross-document nodes in both graphs; admission violations among them: 0; same identity label in both graphs: 245.
- Nodes only the qwen graph has: 280, of which admission violations 141 of 280 (50.4%).
- Of the qwen graph's violating node names, DeepSeek emitted 4 of 141 (2.8%) as an entity anywhere; of its admissible names, 313 of 388 (80.7%).
- Distinct entity names emitted per article: qwen 72.2, deepseek 42.1.

## 7. Exploratory detectors of admission violations (qwen graph)

- builder type (fallback or abstract; chosen after labelling); all nodes, Opus labels: 123 of 139 flags correct; finds 123 of 141.
- surface rule (fixed before labelling); all nodes, Opus labels: 47 of 50 flags correct; finds 47 of 141.
- builder type (fallback or abstract; chosen after labelling); sampled nodes, GPT labels: 40 of 42 flags correct; finds 40 of 42.
- surface rule (fixed before labelling); sampled nodes, GPT labels: 22 of 23 flags correct; finds 22 of 42.
- AUROC of degree for admission on the 93 sampled nodes (GPT labels): 0.51
- AUROC of degree for identity on the 93 sampled nodes (GPT labels): 0.50
- AUROC of n_articles for admission on the 93 sampled nodes (GPT labels): 0.57
- AUROC of n_articles for identity on the 93 sampled nodes (GPT labels): 0.62

## 8. Opus relabel with the builder's type hidden (139 type-flagged and 139 other qwen nodes)

- Admissible-or-not is the same in both passes for 275 of 278 nodes; 0 changes among the nodes the type rule does not flag.
- Against the type-hidden labels the type rule is correct for 120 of 139 flags.

## 9. Second human check: 60 targeted nodes, builder's type hidden (counts per group, not rates)

| Group | Nodes | Pool | Admissible-or-not same as Opus | Merge-or-not same as Opus | Violations: human, Opus | Merges: human, Opus |
|---|---|---|---|---|---|---|
| approx_context_clean_deepseek | 4 | 55 | 4 | 4 | 0, 0 | 0, 0 |
| in_both_graphs | 6 | 185 | 6 | 6 | 0, 0 | 0, 0 |
| merge_flagged | 12 | 36 | 12 | 9 | 2, 2 | 6, 5 |
| abstract_type_admissible | 8 | 11 | 8 | 8 | 0, 0 | 0, 0 |
| approx_context_clean_qwen | 4 | 47 | 4 | 4 | 0, 0 | 0, 0 |
| generic_abstract_type | 10 | 69 | 10 | 10 | 10, 10 | 0, 0 |
| generic_other_type | 4 | 15 | 4 | 4 | 4, 4 | 0, 0 |
| relation_only | 12 | 36 | 12 | 12 | 12, 12 | 0, 0 |

- Human vs opus (n=60): admissible-or-not same 60; merge-or-not same 57 (κ 0.7); six-way identity same 53.

- Human vs deepseek (n=60): admissible-or-not same 59; merge-or-not same 54 (κ 0.57); six-way identity same 45.

- Human vs gpt (n=22): admissible-or-not same 22; merge-or-not same 20 (κ 0.7); six-way identity same 19.
- Names labelled in both graphs: 3; given the same labels in both: 3.
- Median seconds per node: 10.

## 10. Whole graphs (the other sections cover cross-document nodes only)

- qwen: 3574 nodes, 3007 edges, 697 nodes with the builder's fallback type; 529 cross-document nodes.
- deepseek: 1657 nodes, 1846 edges, 8 nodes with the builder's fallback type; 312 cross-document nodes.
- First human check, median seconds per node: 35.

## 11. Relation records behind the nodes made only by the relation step (qwen graph)

- All 44 nodes have the builder's fallback type and no entity record. 44 of them are the target of a parsed relation record (219 records in all); they are the source of 0.
- Behind the 40 clause-fragment or junk nodes: 207 relation records. The source is an emitted entity name in 202; the keywords field (the one after the target) is one in 131; both in 129.
- Example, "plays for": target of 25 records in 4 articles; the keywords field is an emitted entity name in 25.
- qwen, whole graph: 3449 relation records, 3228 parsed with five fields (the builder uses no other; 221 are left out of the comparison); target matches no emitted entity name in 1152 of 3228 (35.7%), source in 37 of 3228 (1.1%).
- deepseek, whole graph: 2299 relation records, 2299 parsed with five fields (the builder uses no other; 0 are left out of the comparison); target matches no emitted entity name in 7 of 2299 (0.3%), source in 3 of 2299 (0.1%).

## 12. "Created only as a relation endpoint" used as a filter (qwen graph, Opus labels)

- Flags 44 nodes; 43 are violations and 1 is admissible. It catches 40 of 43 (93.0%) of the clause-fragment or junk nodes and 43 of 141 (30.5%) of all violations.

## 13. Identity among nodes that both annotators call admissible (merge = HOMONYM or MIXED)

| Pair | Nodes | Both admissible | Same-or-not agreed | Merges: first, second, both | Metonymy: first, second, both |
|---|---|---|---|---|---|
| Opus, DeepSeek (qwen) | 529 | 386 | 364 | 19, 18, 12 | 16, 3, 1 |
| Opus, DeepSeek (deepseek) | 312 | 311 | 303 | 5, 6, 2 | 4, 1, 1 |
| Opus, GPT (sample) | 145 | 103 | 102 | 14, 13, 13 | 9, 10, 8 |
| Human, Opus (first check) | 30 | 19 | 19 | 3, 3, 3 | 4, 4, 4 |
| Human, Opus (second check) | 60 | 32 | 30 | 6, 5, 4 | 1, 2, 1 |
| Human, DeepSeek (second check) | 60 | 31 | 28 | 6, 8, 5 | 1, 0, 0 |

## 14. Identity among admissible nodes, with and without metonymy (Opus labels)

- qwen: merges 20 of 388 (5.2%); merges or metonymy 36 of 388 (9.3%).
- deepseek: merges 5 of 312 (1.6%); merges or metonymy 9 of 312 (2.9%).

## 15. Human seconds per node, by the human's own labels (median, n)

- first check, admission violation: 40 s (n=11)
- first check, admissible, same referent: 20 s (n=12)
- first check, admissible, not the same referent: 40 s (n=7)
- second check, admission violation: 7.5 s (n=28)
- second check, admissible, same referent: 10 s (n=25)
- second check, admissible, not the same referent: 10 s (n=7)

All figures quoted in the paper match the released files.
