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
