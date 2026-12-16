# Scripts

`reproduce.py` regenerates the paper's numbers from the released CSV files and needs nothing below.
The other scripts rebuild the pipeline from the source datasets.

Python 3.12; pinned packages are in `../requirements.txt`. Every script writes under its own
`out/` folder. Only `reproduce.py` and `human2_score.py` read the released CSV files; the rest start from the source dataset.
Model calls use temperature 0 and a fixed seed. Scripts marked (calls) send requests to a model.

## What you must supply

| Variable | Used by | What |
|---|---|---|
| `KGE_MHRAG_CORPUS` | `partA/build_graph.py` | MultiHop-RAG `corpus.json` |
| `KGE_EMBED_URL` | `partA/build_graph.py` | text-embeddings-inference `/embed` endpoint, Qwen3-Embedding-0.6B |
| `KGE_QWEN_URL` | `partA/build_graph.py qwen` | chat-completions URL of a llama.cpp server with Qwen3-4B-Instruct-2507 (Q4_K_M) |
| `KG_LLM_ENDPOINT`, `KG_LLM_API_KEY` | every DeepSeek call (`llm.py`) | chat-completions URL and key for DeepSeek-V4-Flash |
| `KGE_QWEN_IDX`, `KGE_DEEPSEEK_IDX` | optional | index folders, if not `partA/out/idx_sports50_<build>` |

## In order

1. `build_graph.py qwen` and `build_graph.py deepseek` (calls): the two graphs.
2. `bridges.py <build>`: every cross-article node, with the surface triage used as the rule baseline.
3. `silver.py <build>` (calls; `--dry` counts them): the DeepSeek labels. `--ctxfix` is the second pass for nodes whose
   name was not found verbatim in the passages.
4. `sample_human.py`: the stratified sample of 145 and its key. `sheet_all.py`: blind sheets for all remaining nodes.
5. The Opus, GPT and human annotators filled the sheets outside these scripts, following the released instructions;
   their label files go in `out/human/` and `out/human_all/`.
6. `analysis.py`, then `opus_all.py`: `RESULTS_A.md`. `agreement.py <a> <b>`: agreement between two label files.
   `path_split.py`: the creation-path split and the type-field rule.
7. After the outside review: `sample_human2.py` (the targeted second human sheet, builder type hidden),
   `human2_score.py` (scores the labelled sheet; it reads the released `nodes.csv` for the model labels) and
   `sheet_typeblind.py` with `typeblind_score.py` (the type-hidden Opus relabel).

## What was checked for this release

Without model calls: `bridges.py` reproduces both saved node lists exactly; `analysis.py` and `opus_all.py` regenerate
`RESULTS_A.md` unchanged; `path_split.py`, `agreement.py` and the `--dry` mode of `silver.py` give the released
counts. Not re-run: any model call, `build_graph.py`. `relations.csv` and the two `shown_*.csv` files are written by
the release build, which is not shipped; the data card describes how each column is derived.
