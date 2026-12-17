# KGE-DIAG v0.5

A diagnostic resource for node admission and identity in knowledge graphs built by language models.
Archive: https://doi.org/10.5281/zenodo.25247057. Repository and issue tracker (report errors there): https://github.com/Qorsa-research/kge-diag. Paper: to be added. Licences: see `LICENSE.md` (data and documentation CC BY 4.0, code MIT).

**What the labels are.** Model-made diagnostic annotations with small human checks, not gold. The admission labels are
the better-supported part: they are consistent across three model annotators, two human checks and a relabel with the
builder's type hidden. The identity labels are provisional: annotators agree less on which nodes are merges, so treat a
merge label as a candidate for adjudication. Agreement with any one annotator's labels is not accuracy.

To regenerate every count, rate and agreement figure in the paper's Section 3 from the files here, with no model call, key or network:

    python scripts/reproduce.py

It needs only the Python standard library, prints the tables saved in `RESULTS.md`, and fails if any figure the paper
quotes no longer matches the files.

## The data: cross-document nodes (`partA/`)

Two graphs were built with LightRAG 1.5.7 (default prompts, 1,200-token chunks, 100 overlap, no gleaning, temperature 0)
from the same 50 sports articles of MultiHop-RAG, once with Qwen3-4B (`build = qwen`) and once with DeepSeek-V4-Flash
(`build = deepseek`). Every node whose source chunks come from two or more articles is labelled: 529 and 312 nodes.

| File | Rows | Content |
|---|---|---|
| `partA/articles.csv` | 50 | article id, source URL, position in the source corpus file, length in characters, SHA-256 of the text |
| `partA/graphs.csv` | 2 | whole-graph counts per build: nodes, edges, nodes with the builder's fallback type |
| `partA/nodes.csv` | 841 | one row per cross-document node: builder type, degree, articles, creation step, context flag, and the labels |
| `partA/node_chunks.csv` | 2,935 | the chunks each node was merged from |
| `partA/extractions.csv` | 7,313 | every entity record the extractor emitted, per chunk, before merging: name and type |
| `partA/relations.csv` | 5,748 | every relation record the extractor emitted, per chunk: source and target as written |
| `partA/shown_contexts.csv` | 3,087 | what the annotators were shown, part 1: the contexts of each node, as article offsets |
| `partA/shown_relations.csv` | 2,935 | what the annotators were shown, part 2: the relations of each node, in order |
| `partA/human_check2.csv` | 60 | the second human check: 60 targeted nodes, their group, and the human labels |
| `partA/typeblind_relabel.csv` | 278 | a second Opus pass with the builder's type hidden, next to the original Opus labels |
| `partA/ANNOTATOR_INSTRUCTIONS_v1.md` | | the instructions Opus and GPT received (v1). The DeepSeek annotator received the `SYSTEM` prompt in `scripts/partA/silver.py`: the same labels in the same order, with different examples |
| `partA/ANNOTATOR_INSTRUCTIONS.md` | | v1.1, for the human checks: same label definitions, plus a procedure, tie-break notes and worked examples |
| `partA/RESULTS_A.md` | | the first analysis (rates with bootstrap intervals, baseline detectors); superseded by `RESULTS.md` for the paper's numbers |

**Policy.** Labels are judged against an instance-centric policy: a node should denote one identifiable real-world
thing. LightRAG's default prompt is broader (it offers types such as event, concept and method), so a violation of
this policy is not always an extraction error. An admitted node must have a name fit to identify one particular
referent. Clause fragments and junk (`CLS`, `JNK`) are malformed extraction outputs, which an entity-centric graph
does not hold as nodes; kinds, roles and references (`GEN`, `ROLE`, `REF`) are policy-dependent violations:
they violate this policy but may be wanted in a graph built for another purpose. The instructions offer an unsure label, UNS, for contexts that are not enough to decide. It was used once: `identity_gpt` of `France Rugby Team` (`deepseek` build).

**Labels.** `admission_*`: SPC (a specific entity, admissible), GEN, ROLE, CLS, REF, JNK. `identity_*`: SAME,
HOMONYM, MIXED, METONYMY, GENERIC, ARTIFACT, and UNS once (see Policy). GENERIC and ARTIFACT restate an admission violation, so identity is
informative only for admissible nodes. The instructions define each label.

**Annotators. The labels are model-made diagnostic annotations, not gold.**
- `*_deepseek`: DeepSeek-V4-Flash, one call per node, all 841 nodes, December 2026 (1,056 calls in all: 841 labels,
  175 relabels of the nodes first shown an article with no context, and 40 smoke-test calls). On the `deepseek` build it is also the extractor.
- `*_opus`: Claude Opus 5.5 (`claude-opus-5-5`), all 841 nodes in nine batches, blind to the build and to other labels.
- `*_gpt`: GPT 6.2 on a stratified sample of 145 nodes (`sample_id` set). `stratum`, `stratum_N`, `stratum_n` and
  `sampling_p` give the design; the strata are build by DeepSeek identity group: on `qwen`, SAME, GENERIC, ARTIFACT and IDENTITY_ERR (HOMONYM, MIXED or METONYMY); on `deepseek`, SAME and NOT_SAME (anything else). Rows outside the sample have empty stratum columns; their stratum follows from `identity_deepseek`. Sampling seed 20261211.
- `*_human`: one person, a co-author of the paper, on 30 of the sampled nodes (19 `qwen`, 11 `deepseek`), blind to the
  model labels, reading instructions v1.1 (Opus and GPT read v1). `human_seconds` is the time spent on the node.
  One person and 30 nodes: a sanity check.
- `human_check2.csv`: a second human check by the same person on 60 other nodes, labelled with the builder's type hidden and blind to the
  model labels (instructions v1.1). The nodes were chosen to test weak points, so the file supports counts per group,
  not rates: `group` names the reason a node was chosen and `group_pool` the number of nodes it was drawn from
  (seed 20261215). Groups: made only by the relation step; labelled a merge by any annotator; given an abstract type
  by the builder but called admissible; generic kinds; approximate context but labelled clean; names in both graphs.
- All of the above saw the type the builder gave the node. `typeblind_relabel.csv` repeats the Opus pass with the type
  hidden for the 139 `qwen` nodes whose type is the fallback or one of event, concept, method, data, and for 139
  random other `qwen` nodes; `type_flagged` says which of the two groups a node is in.
- Four example strings in the instructions' label definitions are names of labelled `qwen` nodes (`Defense`,
  `Quarterback`, `passes to`, `Hamstring injury` in two capitalisations), so the annotators were given the intended
  label for these five nodes. The instructions' statement that no example comes from the sheets does not hold for them.

**Other columns of `nodes.csv`.**
- `degree`: the node's degree in the whole graph. `articles`: the articles of its source chunks, separated by spaces.
- `creation_path`: `entity` when the node's name occurs in an entity record of the extractor's raw replies,
  `relation-only` when it occurs only as a relation endpoint (the builder then creates the node with type `UNKNOWN`).
  Names are matched after trimming quotes and whitespace and folding case.
- `context_exact`: 0 when, for at least one article, the node's name does not occur verbatim, so the annotators saw an
  approximate context (matched on the longest word of the name, or the start of the source passage).
- `surface_rule`: a triage written before any labelling (SAME, REVIEW, GENERIC, ARTIFACT), kept as a baseline.

**Entity and relation records (`extractions.csv`, `relations.csv`).** The extractor writes an entity as `entity`,
name, type, description, and a relation as `relation`, source, target, keywords, description. Both files are the raw
replies split into records with the builder's own parser (LightRAG 1.5.7, including its repair of run-together
records and corrupted field delimiters; up to v0.4 `extractions.csv` used a plain line split, which missed 64
records and left description text in 121 rows). Every entity record has four fields. For relations, `n_fields` is the number of fields; the builder uses a record only when it has five (`parsed_as_relation = 1`) and may still drop it later (for
example when source and target are the same). `source` and `target` are fields 2 and 3 as written; the keywords and
description fields are not released because they paraphrase the articles. `source_is_entity_record`,
`target_is_entity_record` and `field4_is_entity_record` say whether that field (field 4 is the keywords slot) is a
name in `extractions.csv` for the same build. Join to `nodes.csv` on `build` and the name,
matched after trimming quotes and whitespace and folding case, and to `node_chunks.csv` on `chunk_id`. Node names are case-sensitive in the graph: six names are two `qwen` nodes each that differ only in capitalisation (for example `Field goal` and `Field Goal`), so a case-folded join returns both. The exact `node` string with `node_chunks.csv` separates them. Every
`relation-only` node is the target of a parsed relation record in each of its chunks, and is never a source or an
entity record.

**What the annotators were shown (`shown_contexts.csv`, `shown_relations.csv`).** Every annotator received the same
text for a node: its name, the builder's type (left out for `typeblind_relabel.csv` and `human_check2.csv`), one or
two contexts per article for up to six articles (the first six in the `articles` column; 11 nodes span seven to ten), and up to eight relations. `shown_contexts.csv` lists the contexts
in the order shown: `start` and `end` are character offsets in the article text, and the context is that span with
line breaks replaced by spaces (`context_sha256` is its SHA-256, to check a reconstruction). `found_by` is `name`
(the node's name occurs there as a substring, case ignored; in 44 of the 2,734 such contexts, on 27 nodes, it occurs only inside a longer word, usually a plural, and `context_exact` does not mark these), `name_word` (the name does not occur in the article; the context is
around `matched_word`, the longest word of the name that does) or `passage_start` (neither occurs; the first 320
characters of the node's first chunk in that article). `shown_relations.csv` lists the relations in the order shown:
the neighbour, and the chunks the edge comes from. Each relation line also carried the first 160 characters of the
builder's edge description, which is not released. The release build checks that these rows, with the withheld
descriptions, rebuild the saved input of all 841 nodes exactly. `context_exact = 0` marks 175 nodes with an article
where the name does not occur verbatim; for 173 of them such an article is among the six shown.

**Offsets.** `chunk_start` and `chunk_end` are character offsets of the chunk in the article text. `chunk_sha256` is the SHA-256
of that span in UTF-8; every chunk has at least one entity record, so `extractions.csv` lists all 144 chunks of each build.
`name_start` is the character offset in the article text (like `chunk_start`, not relative to the chunk) of the first
occurrence of the emitted name inside that chunk, matched case-sensitively. It is empty when there is none
(`name_verbatim = 0`, 1,818 of 7,313 records; in 787 of these the name occurs with different capitalisation).

**Source text is not included.** Article text, the builder's entity and relation descriptions, the keywords field of relation records and annotator notes are withheld
because they reproduce or quote the articles. The articles come from `corpus.json` of the MultiHop-RAG dataset on
Hugging Face (`yixuantt/MultiHopRAG`, revision `71ac0d0bd1f951d2d6b70311f7d2ae404e1ffa82`; ODC-BY on its dataset
card; the articles belong to their publishers). The copy used here is byte-identical to the file at that revision
(6,785,567 bytes, Git blob hash `bb98345ef3921312aad05fd117b5a3e39888de2c`, checked 2026-12-16). `corpus_index` is the article's position in that file, and `sha256`
is the SHA-256 of `title + "\n\n" + body` with leading and trailing whitespace removed, in UTF-8.

## Scripts

`scripts/reproduce.py` is described above. The rest of `scripts/` is the code that built the graphs, made the DeepSeek
labels, prepared the other annotators' sheets and drew the samples; `scripts/README.md` gives the order and what each step needs, and `requirements.txt`
the pinned versions. The graph-build script is a merged, configurable form of the two build scripts that were run and
has not been re-run end to end; a rebuild will not reproduce the released graphs node for node. The source dataset
is not redistributed.

## Known limits

One pipeline, one domain, 50 articles, one build per extractor, and two extractors that differ in more than size.
Only cross-document nodes are labelled; missed merges are not measured. How nodes are created is specific to
LightRAG, so the creation-step split may not carry over to other builders. Both human checks are small and fast
(median 35 and 10 seconds per node) and were done by one author. Identity is labelled per node, not per mention, so
a merge label does not say which mentions belong together.
