# TODO

Open items for this repository, most urgent first.

- [ ] Sign-off for the open release, then make the repository public.
- [ ] Publish the Zenodo record. Its DOI (10.5281/zenodo.25247057) is reserved and in `README.md`, and resolves once the record is published.
- [x] `CITATION.cff` (v0.5).
- [ ] Add the paper link.
- [x] Human labels for the 30-item subset of the Part A sample, with agreement figures (v0.2).
- [ ] A second human annotator; the one check so far is by a co-author.
- [x] Scripts: graph build, node labelling, sampling and analysis (v0.3, `scripts/`).
- [ ] Re-run `scripts/partA/build_graph.py` end to end and add a script that rebuilds the release tables from a fresh run.
- [x] `requirements.txt` with pinned versions, and `scripts/reproduce.py` for the paper's tables (v0.4).
- [x] Labels from the second, targeted human check (60 nodes, builder type hidden): `partA/human_check2.csv`.
- [x] Relation records, and a manifest of what the annotators were shown (v0.5): `partA/relations.csv`, `partA/shown_*.csv`.
- [x] The exploratory endpoint probes of v0.4 and earlier (`partB/`) are not part of the release from v0.5.
- [ ] Independent human double annotation with adjudication, starting with merge labels; mention-level identity labels.
