# Phase C - chain and sequence resolver for the docking collection

**Author:** Khalid Zaman, Research Assistant Professor (RAP). **Supervisor:** Prof. Zhaoxi Sun, SUAT.

## Why

`pose_targets.csv` holds 28 interaction-energy targets for each of 3,755 docking
complexes, but the complexes are keyed by identifier only. Without sequences the
targets cannot be joined to the chain-aware affinity table, cannot be embedded,
and cannot be screened against the held-out test clusters. This block supplies
them from the reference structures inside the archives themselves, so no external
lookup and no network access is needed.

## Where the sequences come from

Every archive carries `ref.i.pdb` and `ref.com.pdb`. Measured layout (probe job
677877): they sit at members 3 and 5, but member 2 is `dock.pdb`, which is 9-13
GB in the full-form archives. A gzip stream must be read in order, so reaching
the reference costs 29-40 s per complex; the small-form archives have no
`dock.pdb` and are instant.

## Structure of the reference files

Verified on 3a67_YLH (job 677879):

- There is no chain identifier in column 22. Every molecule is written into the
  same unnamed chain.
- Molecules are separated by `TER` records, and residue numbering runs straight
  on across them (129 then 130), so numbering cannot split them but `TER` can.
- `ref.com.pdb` is the whole complex, `ref.i.pdb` the first molecule alone.
- Both files appear three times in the archive; the reader stops after the first
  pair.

## Method

`phase_c/ref_chains.py` reads `pose_targets.csv`, takes its share of the rows
from the Slurm array task number, opens each archive with Python's `tarfile`,
extracts the two reference files, splits each on `TER` and translates the
residues to one-letter sequences. One row is written per molecule, with the
chain letter taken from the complex name only where the number of molecules
equals the number of letters; otherwise the chain is left blank and
`chains_match` is 0, so nothing is guessed.

`phase_c/ref_partners.py` then collapses `ref_chains.csv` to one row per
complex: the first molecule as partner A, the remaining molecules as partner B.

## Throughput - the lesson of this block

The work is disk-bound, not CPU-bound. The first full run (job 677888) put all
20 array tasks on one node and they contended for the same disk: each completed
only 26 of its 188 complexes in four hours, about 554 s per complex against the
29-40 s measured on an idle disk, roughly sixteen times slower. It was cancelled.

Resubmitted as job 678111 with `--array=0-19%4`, four concurrent readers, on
partitions cpu03-08. All 20 tasks completed with **0 failures** over all 3,755
complexes. Four concurrent readers is the recipe for any job that reads these
archives.

## Results

- `ref_chains.csv` - 13,643 molecule rows, 3,755 distinct complexes.
- `complex_partners.csv` - 3,755 rows, 2.2 MB, columns `complex, pdb_code,
  source, n_mol, name_chains, chains_match, chain_a, len_a, len_b_total,
  n_mol_b, seq_a, seqs_b` (the partner-B molecules joined by `|`).
- Every one of the 3,755 rows of `pose_targets.csv` joins to a sequence row.

## Name-to-molecule agreement

246 of 3,755 complexes (6.5%) do not match their name:

| group | count | note |
|---|---|---|
| no chain letters in the name | 213 | 118 with 2 molecules, 95 with 3 |
| `<code>_r` naming form | 26 | all exactly 2 molecules |
| genuine disagreement | 7 | listed below |

The seven: 4krp_ACD (4 molecules, 3 letters); 7n08_FHL, 7n0x_GHL, 7whz_ACE
(2 molecules, 3 letters); 7q1u_AB, 7q6z_AB, 7r6w_BA (3 molecules, 2 letters).

Four naming forms are now known: `3a67_YLH`, the no-underscore `7zr7ADE`, the
bare four-character `7qtk`, and `<code>_r`. The PDB code is always the first
four characters.

**Decision:** the chain letters are a convenience label, not the data. The
molecules are separated correctly for all 3,755 complexes whatever the name says,
so the key used downstream is the structure - molecule 0 is partner A, the rest
are partner B - and the chain letter is carried only where it is certain.

## One-residue check

`ref.i.pdb` equals molecule 0 of `ref.com.pdb` for 3,734 of 3,755 complexes. The
21 that differ differ by exactly one residue, `ref.i.pdb` always the longer, and
it is the C-terminal one: for 4fql `ref.i.pdb` ends `...VDKRVEPKSC` against
`...VDKRVEPKS` in the complex, the inter-chain disulfide cysteine. Sequences are
therefore taken from `ref.com.pdb`, which carries every molecule.

## Cluster facts established here

- Compute nodes have no `tar` program; it exists on the login node only. Any job
  reading these archives must use Python's `tarfile`.
- An `export` line placed above the `#SBATCH` block silences every directive
  below it, including the partition. Directives first, commands after.

## Next

Embed the sequences, join the targets to the chain-aware table, and screen the
collection against the held-out test clusters before any training use.
