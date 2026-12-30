# Phase C - leakage screen of the docking collection

**Author:** Khalid Zaman, Research Assistant Professor (RAP). **Supervisor:** Prof. Zhaoxi Sun, SUAT.

## Why

The docking collection supplies 28 interaction-energy targets for 3,755 complexes.
If any of those complexes resembles a protein in the held-out evaluation set, then
training on them inflates the final numbers and the result cannot be defended.
This screen is therefore run before the embeddings, not after, so that no effort
is spent on data that has to be discarded.

## The standard - unchanged from block two

The threshold and the test set are not chosen here. They were fixed when the
synthetic candidate pairs were de-leaked (`phase_c/block2_deleak.py`,
`phase_c/block2_deleak.sh`) and the same ones are applied, so both halves of the
training data meet one bar:

- clustering `mmseqs easy-cluster --min-seq-id 0.3 -c 0.8 --cov-mode 0`,
  i.e. 30% sequence identity over 80% coverage;
- a protein **leaks** if it shares a cluster with any evaluation test protein;
- a complex is rejected if any of its molecules leaks;
- the test set is the clean affinity test split plus the Bernett interaction test
  split, listed in `phase_c/eval_test_ids.txt` - 3,880 proteins, falling into
  2,885 clusters;
- protein identity is the project's stable sequence id: the first twelve hex
  characters of the SHA-1 of the uppercased, whitespace-stripped sequence.

## Pipeline

| step | script | job |
|---|---|---|
| sequence ids and FASTA | `dock_deleak_prep.py` / `dock_prep.sh` | 678681 |
| combine with test sequences | `dock_deleak_union.py` / `dock_union.sh` | 678682 |
| cluster at 30% / 80% | `dock_cluster.sh` | 678683 |
| apply the rule | `dock_deleak.py` / `dock_deleak.sh` | 678684 |
| final table | `dock_training_table.py` / `dock_table.sh` | - |

## Results

6,460 distinct sequences over the 3,755 complexes.

| check | result |
|---|---|
| exact sequence matches to a test protein | 0 |
| complexes sharing a 30% cluster with a test protein | 270 (7.2%) |
| complexes clean | 3,485 |
| PDB codes with some complexes leaking and some not | 23 |
| **complexes kept after code-level removal** | **3,461** |
| complexes dropped | 294 (236 PDB codes) |

**The exact-match result is weak evidence and is not evidence of cleanliness.**
Our sequences are read from crystal coordinates, so disordered residues and
expression tags are absent, while the test identifiers were hashed from full
database sequences. The same protein therefore hashes differently in the two sets,
and zero exact matches was expected whatever the true overlap. The 30% clustering
is the screen that counts, and it rejected 270 complexes.

## Removal is at the PDB-code level

A PDB code appears in the collection as several chain combinations, and 23 codes
had some combinations leaking and others not. Keeping the clean combinations of a
contaminated structure would still place that structure's sequences in training,
so every complex of a contaminated code is removed. That costs 24 complexes beyond
the 270 and is the correct price for a defensible evaluation. For the same reason
the train/validation/test split must be made on the PDB code.

## Output

`phase_c/docking_training_table.csv` - 3,755 rows, 3.1 MB: the 28 interaction-energy
targets, both partners' sequences and lengths, and the columns `leaks`, `leak_code`
and `keep`. Nothing is deleted; `keep = 1` selects the 3,461 usable complexes, so
the decision stays visible and can be revisited if the evaluation set changes.

Supporting files in `~/Projects/PPI_Project/ppi-data/phase_c/`:
`docking_proteins.fasta`, `docking_complex_proteins.csv`, `union_dock_deleak.fasta`,
`dock_clust_id0.3_cluster.tsv`, `docking_deleak.csv`.

## Next

Embed the kept sequences with ESM-C and join the targets to the chain-aware table.
