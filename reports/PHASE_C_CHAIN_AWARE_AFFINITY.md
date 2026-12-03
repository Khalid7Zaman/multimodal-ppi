# TriWeave Phase C: chain-aware rebuild of the experimental affinity table

**Author:** Khalid Zaman, Research Assistant Professor (RAP).  **Supervisor:** Prof. Zhaoxi Sun, SUAT.
**Project:** TriWeave (multimodal-ppi).  Phase C, block three.

## Why the table was rebuilt

The group asked that every row of the affinity data reflect how many protein chains the measured
value actually covers, and that antibody-antigen complexes carry at least three sequences, because
an antigen is bound by the heavy and the light chain at once.

The Phase 1 table could not express this. When one side of a complex held several chains, the
loader concatenated them into a single sequence with no separator, so an antigen bound by an
antibody appeared as two proteins and the boundary between heavy and light was lost. The chain
letters survived in `receptor_chains` and `ligand_chains`, but the sequences did not. The same
limitation applies to `experimental_affinity_pairs.csv`, the file handed to the simulation
collaborator.

The raw source, `affinity/ppb/filtered.csv`, keeps each chain as its own comma-separated piece, so
nothing had been lost permanently. Across all 8,207 complexes the number of chain letters equals the
number of sequence pieces in every single row, measured before the rebuild, so the separator is
reliable and the split needs no inference.

## What was built

`phase_c/build_affinity_chains.py`, run on a compute node through Slurm, writes two files under
`~/Projects/ppi-data/phase_c/` (outside git, like the rest of the data):

- **`affinity_complexes_chainaware.csv`** — one row per complex. Every chain is kept separate inside
  semicolon-separated fields, and the chain counts are explicit: `n_chains`, `n_receptor_chains`,
  `n_ligand_chains`, with `chain_ids`, `chain_sides`, `chain_roles`, `chain_lengths` and `sequences`
  aligned position by position.
- **`affinity_chains_long.csv`** — one row per chain, for joins and model input: `complex_key`,
  `chain_index`, `chain_id`, `side`, `chain_role`, `chain_role_source`, `length`, `sequence`,
  `n_chains`, `complex_type`, `pKd`, `label_source`.

Both carry `label_source`, which is `experimental` for every present row. Simulated and synthetic
rows are to be appended in the same format with their own value, so that a scale calibration can
later be applied to the simulated rows alone without touching the measured ones. This answers the
group's second point, which asked for no action now beyond leaving room for the calibration.

The Phase 1 CSVs and `experimental_affinity_pairs.csv` were not modified.

## Result

8,207 complexes rebuilt into 20,709 chains. All 8,207 matched the leakage-free split by their
Phase 1 sequences, so the clean train, validation and test portions are unchanged: 6,485, 965 and
757.

Chains per complex:

| chains in the complex | complexes |
|---|---|
| 2 | 5,049 |
| 3 | 2,342 |
| 4 | 707 |
| 5 | 30 |
| 6 | 31 |
| 8 | 42 |
| 11 | 1 |
| 12 | 3 |
| 18 | 1 |
| 20 | 1 |

So 3,158 complexes, 38.5% of the set, cover more than two chains; the Phase 1 table represented all
of them as two sequences.

Complex type, and where the type came from:

| type | source of the type | complexes |
|---|---|---|
| antibody_antigen | the dataset's own `Subgroup` label | 878 |
| antibody_antigen | sequence test | 1,182 |
| tcr_pmhc | the dataset's own `Subgroup` label | 209 |
| other | unassigned | 5,938 |

Chain roles:

| role | how it was assigned | chains |
|---|---|---|
| heavy | sequence test | 1,985 |
| light | sequence test | 1,838 |
| antigen | the side opposite the antibody chains | 2,259 |
| antibody_chain | sequence test, heavy and light both matched | 20 |
| protein | unassigned | 14,607 |

Of the 2,060 complexes identified as antibody-antigen, 1,892 (91.8%) now carry three or more
sequences.

## How roles are assigned, and the accuracy of the test

No role is guessed. The dataset's own `Subgroup` column is used wherever it is filled, which is for
1,087 of the 8,207 complexes (878 antibody-antigen, 209 TCR-pMHC). Elsewhere a sequence test is
applied: antibody variable domains end in two conserved stretches, a heavy-chain `WGxG` pattern and
a light-chain `FGxGTK` pattern, and a complex is called antibody-antigen when at least one chain
matches each. Every row records which of the two gave its answer, in `complex_type_source` and
`chain_role_source`, so an inferred label is never read as a measured one.

Two earlier candidate rules were tested and one was rejected on the evidence:

- **Chain letters H and L: rejected.** Only 381 of the 878 known antibody-antigen complexes have
  both an H and an L chain, so the letters miss more than half of them.
- **The sequence test: adopted, with its error measured.** Against the dataset's own labels it
  identifies 640 of the 878 known antibody-antigen complexes (72.9%) and fires on 3 of the 209
  TCR-pMHC complexes (1.4%). It is therefore specific but incomplete: it misses roughly a quarter of
  true antibody complexes, which stay typed `other` with role `protein`. A missed complex loses its
  role labels, not its chains or its chain count, so the counts the group asked for are exact for
  all 8,207 complexes while the roles are complete for 2,060 of them.

The 1,182 complexes typed by the sequence test alone have not been confirmed against an external
antibody database. Raising the role coverage would need such a source, for example a numbering
scheme fitted to the variable domains, and is worth doing only if the group wants role labels on the
remaining complexes.

## Consequence for the simulation hand-off

`experimental_affinity_pairs.csv`, already sent for the MM/GBSA work, holds the welded sequences and
so understates the chains of 3,158 complexes. It should be replaced by the chain-aware files, and
the synthetic generation must follow the same per-chain format.

## How to reproduce

From `~/Projects/multimodal-ppi` on the cluster, on a compute node rather than the login node:

```
srun --partition=cpu01_96_short --cpus-per-task=2 --mem=8G --time=00:30:00 --pty python phase_c/build_affinity_chains.py
```
