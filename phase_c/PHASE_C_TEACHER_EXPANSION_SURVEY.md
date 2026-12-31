# TriWeave Phase C: widening the distillation teacher set, survey and cost check

**Author:** Khalid Zaman, Research Assistant Professor (RAP). **Supervisor:** Prof. Zhaoxi Sun, SUAT.
**Project:** TriWeave (multimodal-ppi). 2026-12-30.

Prof. Sun asked for more teachers for lateral training, PPLM-Affinity and other current models,
with a cost check first. This document answers that. No model was installed and nothing was run
on the cluster beyond two short jobs that measured our own candidate set. The conclusion is
negative and is reported as such: no additional teacher was found that adds independent signal.

## Criteria

A candidate had to clear four bars, in this order, because each is cheaper to test than the next.

1. It must apply to the data we would label. The de-leaked candidate set is 224,139 pairs with
   no complex structures, so a model needing an experimental structure cannot label any of them.
2. It must predict absolute affinity, not a mutation-induced change.
3. Its training corpus must be independent of ours. Our experimental affinities come from
   PPB-Affinity, on which PPLM-Affinity was fine-tuned. A second teacher trained on the same
   collection adds bias, not information.
4. Its licence must permit use, and its weights must actually be released.

## What the candidate set is, measured

Two jobs read candidate_pairs_clean.csv and candidate_proteins.fasta directly, because the fourth
criterion for one candidate turned on what the set contains.

The table holds 224,139 pairs with columns pair_key, taxid, protein1, protein2, protein1_id,
protein2_id, combined_score, len1, len2. Every identifier is a STRING proteome entry with an
Ensembl-style name and a STRING combined score. The pairs span exactly 15 model organisms:
human 43,969, mouse 35,673, arabidopsis 30,485, yeast 26,891, zebrafish 15,245, fly 15,019,
S. pombe 13,653, C. elegans 9,601, E. coli 6,512, D. discoideum 6,299, Synechocystis 5,932,
P. aeruginosa 4,916, B. subtilis 4,572, M. tuberculosis 3,645, M. jannaschii 1,727. They use
44,117 distinct proteins. No non-STRING identifier form is present. The protein FASTA headers are
bare hashes carrying no source annotation, so nothing in the set marks a protein as an antibody.

This is a general protein-interaction set across model proteomes. It is not an antibody-antigen set.

## Candidates that could label a structure-less pair set

**AbAffinity.** Sequence-only, outputs absolute pKd, a frozen ESM-2 650M backbone with a compact
interaction module. Trained on SAAINT-DB, 2,575 complexes, which is the only training corpus found
that is independent of PPB-Affinity. MIT licence, read from the repository licence file. Reported
Pearson 0.838 under nested ten-fold cross-validation, but 0.567 on a PDB-disjoint split and 0.449
at 90 percent antigen clustering, 0.371 at 70 percent. Weight release is not stated and inference
speed is not published. RULED OUT, on the measurement above: it predicts antibody-antigen affinity
only, and the candidate set contains no antibody-antigen pairs, so it could label almost none of it.

**BindPred.** Sequence-only, log10 Kd, protein language model embeddings into a gradient-boosted
head of about 32,000 trainable parameters. Trained on 11,919 complexes drawn from SKEMPI v2.0,
SAbDab, PDBbind 2020, Affinity Benchmark 5.5 and ATLAS, so overlap with our affinity set is
maximal. Pearson 0.86 on a random-split five-fold cross-validation, but its own cross-subset tests
range from 0.15 to 0.73. Licence not stated. HELD as a cheap agreement check against
PPLM-Affinity only; as a teacher it would reimport the same corpus bias.

**BALM-PPI.** Sequence-only, pKd, ESM-2 650M with low-rank adaptation. Trained on PPB-Affinity,
12,019 of 12,062 entries. Pearson 0.887 random split, 0.730 PDB-grouped, 0.612 below 30 percent
identity, and -0.337 zero-shot on AB-Bind. No licence file. HELD.

**PPBind-1D.** Sequence-only at inference, delta G in kcal/mol. Trained on PPB-Affinity with
deep-mutational-scanning sets. Strict five-fold Pearson 0.648; the authors state that their own
random 80:20 figure of 0.887 leaks. No licence file, no released checkpoint. HELD.

**CrossAffinity.** Reported Pearson 0.575, below the teacher we already hold, and its published
code address returns not-found. RULED OUT.

**SIMBA.** Posted 30 November 2026 with no accuracy figures, training set, code or licence.
Too early to assess.

**MINT.** Not an affinity predictor but recorded here deliberately: a 650M pair-aware language
model pretrained on 96 million interactions over 16.4 million sequences, MIT licence, checkpoint
released. Its pretraining is orthogonal to every affinity corpus, so its value to this project is
as an independent representation, not as a teacher.

## Candidates requiring a complex structure

PPBind-3D (strict cross-validation 0.666), ProBAN (internal R 0.60, external 0.55, no licence),
PRODIGY (a fixed linear contact formula, R -0.73 and RMSE 1.89 kcal/mol on 81 complexes), PRESTO
(delta G from a predicted structure, PDB-grouped RMSE 1.82, weights not public) and Pythia-PPI,
already rejected in the earlier benchmark. None can be applied to pairs that have no structure.

Boltz-2 was assessed and ruled out: its affinity module supports small-molecule ligands only, not
protein-protein, and its maintainers state that the 2.0 affinity outputs are superseded.

## Cost

The anchor is our own measurement from the earlier benchmark: 0.27 seconds per pair for one
650M-parameter forward pass on one graphics card.

- A per-pair model of that scale over 224,139 pairs: about 16.8 hours on one card.
- A two-tower model whose per-protein embeddings are reusable: embed the 44,117 distinct proteins
  once, about 1.7 hours, plus a negligible head. This is our own estimate derived from the 0.27 s
  figure, not a published number.
- The predicted-structure route: PRESTO reports about 25 minutes per complex, almost all of it
  structure prediction. For 224,139 pairs that is roughly 93,400 graphics-card hours, about 10.7
  years on a single card. This is the cost of the route itself, not of any one model, and it is
  what rules out every structure-requiring teacher rather than any judgement about their accuracy.

## Conclusion

No additional teacher adds independent signal. The one candidate with an independent training
corpus cannot be applied to our data; every other sequence-only candidate shares PPB-Affinity or
SKEMPI with PPLM-Affinity and would propagate the same bias into the synthetic labels; every
structure-based model is excluded by the cost of predicting 224,139 complex structures. Licensing
compounds this: four candidates ship no licence file, which reserves all rights by default, so
only AbAffinity and MINT would have been safely usable, and AbAffinity does not apply.

PPLM-Affinity therefore remains the single preheating teacher, and MM/GBSA remains the only
independent anchor for the values the model is finally trained and judged against. That is a
constraint on the design rather than a gap in the search, and it strengthens rather than weakens
the case for the simulation work.

Two practical notes for any later adoption. The cluster cannot reach github.com, so weights must
come through Gitee or a download on the laptop. And MINT is worth revisiting as a second
representation alongside ESM-C, which is a separate question from teaching.

## References

- BindPred, Bioinformatics 2026, doi 10.1093/bioinformatics/btag309
- PPBind-1D and PPBind-3D, PMC13783786
- AbAffinity, bioRxiv 2026.06.19.733375v2
- BALM-PPI, bioRxiv 2026.03.30.715237v1
- CrossAffinity, bioRxiv 2026.02.22.707318v1
- SIMBA, 2026.11.27.769658
- MINT, Nature Communications 2025 (article number to be filled in from the paper); preprint bioRxiv 2025.03.09.642188v2
- ProBAN, Proteins 2024, doi 10.1002/prot.26700
- PRODIGY, eLife 2015, PMC4523921
- PRESTO, preprint
- Boltz-2, maintainers' published guidance on the 2.0 affinity outputs
