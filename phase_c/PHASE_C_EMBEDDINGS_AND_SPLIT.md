# Phase C - docking embeddings and the split design

**Author:** Khalid Zaman, Research Assistant Professor (RAP). **Supervisor:** Prof. Zhaoxi Sun, SUAT.

## Embeddings

The 6,460 distinct docking sequences were embedded with `phase_c/embed_proteins.py`,
unchanged from the coverage analysis, so these vectors share one representation
space with the experimental and synthetic proteins already reported: the ESM-C
large backbone, run offline, per-residue features mean-pooled to one vector.

Sequence lengths are min 29, median 206, mean 205, max 987, so none reaches the
script's 1,022-residue limit and no molecule is truncated.

Run on gpu05 at about 10 proteins per second, roughly one minute in total.
Output `emb_docking.npy` of shape **(6460, 1152)** with `emb_docking.ids.txt`.

### Verification

| check | result |
|---|---|
| unique identifiers | 6,460 of 6,460 |
| FASTA order equals id order | yes |
| non-finite values, all-zero rows | 0, 0 |
| complexes with a protein lacking an embedding | 0 |
| mean pairwise cosine similarity | 0.723 |
| pairs with cosine > 0.9999 | 482 |

The mean cosine of 0.723 is the usual anisotropy of mean-pooled protein language
model vectors, not a collapse - but it does mean raw cosine distance is a poor
similarity measure on these embeddings and should not be used as one.

The 482 near-identical pairs are the same protein with different modelled termini:
their lengths differ by one to three residues, the same effect as the missing
C-terminal cysteine documented in the chain resolver.

## The split design

The earlier decision to split on the PDB code is **superseded** by what the
clustering shows.

Clustering the 6,460 docking sequences at 30% identity over 80% coverage gives only
**703 clusters**. 345 of them span more than one PDB code, between them covering
2,927 of the 2,962 codes, and the largest single cluster spans **1,579 codes**.
So a PDB-code split separates nothing: the same sequences appear on both sides.
Nor can the whole-complex clustering be used as the split key, because one group
would hold half the data.

The cause is the collection itself. The four largest clusters consist almost
entirely of second partners - 1,198 of 1,312, 948 of 991, 972 of 986, 479 of 489 -
that is, the antibody variable domains, which share the immunoglobulin framework
and therefore fall into a few clusters whatever their specificity. Clustering on
whole complexes mostly measures "is this an antibody", which every complex is.

**The split is therefore made on the antigen**, the first partner, which the chain
resolver identifies as molecule 0 of `ref.com.pdb` (equal to `ref.i.pdb`). Antigens
alone fall into 618 clusters, and among the 3,461 usable complexes into **614
groups**:

| group | complexes | share |
|---|---|---|
| largest | 866 | 25.0% |
| second | 183 | 5.3% |
| third | 122 | 3.5% |
| groups holding one complex | 249 | - |

One antigen family holds a quarter of the data. It must fall wholly on one side of
the split; held out as the test set it gives the honest measure of generalisation
to an unseen antigen, which is the question the model exists to answer.

## Output

`phase_c/docking_training_table.csv` gains two columns, `antigen_id` and
`split_group`. With `keep = 1` it is the training set: 3,461 complexes, 614 groups,
28 interaction-energy targets, both partners' sequences, and embeddings addressable
by `antigen_id` through `emb_docking.ids.txt`.

## Next

Assign train, validation and test by `split_group`, then join to the chain-aware
affinity table.

## The train / validation / test assignment

Whole antigen groups are assigned to one side only, so no sequence family appears
on two sides. Within each of two partner-size buckets (total partner-B length below
or above 300 residues) the groups are offered largest-first to whichever split is
furthest below its target share. The procedure is deterministic - no random seed -
so the split can be reproduced from the table alone. Built by `phase_c/make_splits2.py`.

| split | complexes | share |
|---|---|---|
| train | 2,769 | 80.0% |
| validation | 347 | 10.0% |
| test | 345 | 10.0% |

Both size buckets (1,805 small, 1,656 large) are divided 80.0 / 10.0 / 10.0.

### Why stratification was added

The first attempt (`make_splits.py`, kept as `docking_splits_v1_unstratified.csv`)
was clean but not representative: median partner-B length came out 235 in train
against 411 and 413 in validation and test. The cause was a mix effect, not a
difference in kind - the lengths are bimodal, roughly 215 residues for two short
chains and 420 for two full ones, and train happened to take more of the short
mode. Like-for-like the two agreed all along (single-partner 124/121/122,
two-partner 417/419/419), but a model trained mainly on small binders and tested
on large ones would be judged on a shift in the data rather than on what it learnt.
After stratification the medians are 239 / 239 / 249.

### Verification (`check_splits.py`, `check_discrepancy.py`)

- groups appearing in more than one split: 0
- complexes without an assignment: 0
- target medians across train / validation / test: binding -207.65 / -216.93 /
  -223.81, vdw -45.98 / -44.01 / -43.59, electrostatic -230.62 / -244.19 / -251.42

### Secondary evaluation

The largest antigen family, 866 complexes, sits wholly in train and is flagged by
`secondary_heldout_family`. Trained without it, it gives an unseen-antigen-family
test - the harder and more honest question - reported alongside the main split
rather than instead of it.

## Output

`phase_c/docking_splits.csv` - complex, pdb_code, split_group, split,
secondary_heldout_family.
