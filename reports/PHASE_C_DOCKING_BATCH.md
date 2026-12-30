# TriWeave Phase C: the docking collection, first inspection and the supervisor's direction

**Author:** Khalid Zaman, Research Assistant Professor (RAP).  **Supervisor:** Prof. Zhaoxi Sun, SUAT.
**Project:** TriWeave (multimodal-ppi).  Phase C, block three.

The supervisor's group made a large docking collection available, the first part of which now sits on the
cluster. This records what we measured on it, then the supervisor's own account of how it was built and how
he wants it used, which supersedes two of our initial readings. Everything attributed to measurement below
was measured, on the sample sizes stated.

## How the collection was built (from the supervisor)

Monomer structures were predicted for each component, with an antibody heavy-light pair treated as one
component, and the components were then docked against each other with HADDOCK in an ensemble flexible
docking protocol. Predicted monomers and docked complexes complement each other, so their candidates are
merged into a single pool for cheap post-docking reranking, which is the approach of the EnsPlex work.

The collection is built from the PPI sequences that have experimental structures, taken from SAbDab at
around a 2024 version, so a newer release of that database would add structures we do not yet hold.

## What has arrived

Part one is at `/data/public/ppi_data/ppi_docked001`, world-readable, written under another account, with
further parts still being transferred: **1,689 archives**, one per complex, named `<pdb>_<chains>.tar.gz`
or `<pdb>.tar.gz`, totalling **2,775.9 GB**: smallest 27 MB, largest 6,365 MB, average 1,683 MB. The names
resolve to **1,371 distinct structure identifiers**, so some structures appear more than once under
different chain selections.

The supervisor states the complete set will exceed **12 TB** compressed, of which about one fifth has been
transferred, corresponding to **over 40 TB as PDB files**. Converting the poses to a more compact
representation is therefore a requirement of any pipeline we build, not an optimisation.

A 50 MB archive was also copied to `~/Projects/ppi-data/docking_sample/` to learn the layout before the
shared folder was announced. All further work reads the shared folder in place; nothing of this collection
belongs on a laptop, where a single archive would exceed the free space available.

## What an archive contains

Taking `2bse_AE` apart, 2,437 entries: reference structures for each partner and for the complex
(`ref.i.pdb`, `ref.j.pdb`, `ref.com.pdb`) with matching `SS_list` files; two folders `run_example` and
`run_example2`; within each, 100 candidate poses as PDB files in several families, contact files, the
protocol files of a CNS-based restrained docking with a water-refinement stage, HADDOCK scoring files, and
a `feature/` folder carrying one value per pose across dozens of score terms for the complex and for each
partner, together with `DockQ.dat`, `TMscore.dat` and per-partner TMscore files. The `results/DockQ.dat`
files are empty, 0 bytes; the usable values were those under `feature/`.

**The supervisor's clarification changes how this is to be read.** Those `run_example` folders are an
example of the protocol, not the data: in general there are **more than 6,000 docked structures per
complex**, the poses to use are in **`dock.pdb`**, and the experimental reference is **`ref.com.pdb`**.
DockQ is to be recomputed from those two rather than taken from the example folder.

`5d93_DFE.tar.gz`, 1,867 MB, holds only **8 entries**: the reference structures, the `SS_list` files and a
single `dock.pdb`, with no `run_example` and no `feature/` folder. Read against the clarification above,
that archive is the plain form of the data rather than an anomaly. Both forms occur, and which is which
has now been measured across the whole of part one; see the census below.

## What a `dock.pdb` holds, measured

`5d93_DFE/dock.pdb`, 8,756 MB, was read end to end on a processor node, counting pose blocks and reading the
energy fields out of the `REMARK` lines.

| quantity | measured value |
|---|---|
| pose blocks in the file | 18,000 |
| atom records | 112,865,600 |
| `MODEL` records | 0 (poses are separated by their `REMARK FILENAME` block, not by `MODEL`) |
| distinct `FILENAME` values | 400 |
| distinct binding-energy values per `FILENAME` | 45, for all 400 names |
| binding energy, minimum | -271.73 |
| binding energy, maximum | 71.02 |
| binding energy, mean | -42.54 |
| poses with positive binding energy | 2,403 of 18,000 |

Each pose name therefore recurs forty-five times with forty-five different binding energies, so the repeats
are separate structures and not duplicated records. 18,000 poses for this complex is well above the
supervisor's general figure of more than 6,000; it is one complex, measured, and not a rate for the
collection. Output: `~/Projects/ppi-data/phase_c/dock_energies_5d93_DFE.csv`.

The compression this implies is the point the supervisor made: the physical quantities of this complex fit in
a table of a few hundred kilobytes, against 8.7 GB of atomic coordinates carrying them. Every pose in the
collection has to be read once, and only the quantities kept.

## Per-pose energies in the pose files

The supervisor points out that each pose carries its own energy decomposition in the `REMARK` lines of the
pose file: the gas-phase interaction terms (total, bonds, angles, improper, dihedral, van der Waals,
electrostatic, restraint terms), a desolvation energy, the internal energy of the free molecules and of the
complex, a binding energy, and the buried surface area. These are force-field quantities computed during
docking, already present, at no further compute cost. They have not yet been read out of a pose file in
this project; doing so is the first step of the next piece of work.

## Pose quality, measured on the example subset

Measured from `feature/DockQ.dat`, which the clarification shows covers the **example** poses, 100 per run
and two runs per complex, not the full pool of more than 6,000. The figures below therefore describe the
example subset and are a lower bound on what the full pool contains. Scale: below 0.23 incorrect, 0.23 to
0.49 acceptable, 0.49 to 0.80 medium, above 0.80 high.

A first sample of **9 complexes** confirmed the per-run structure. A wider sample of **41 archives**, twenty
antibody-antigen and twenty other drawn evenly across the usable pool plus one deliberately included case,
gave DockQ for **40**:

| verdict on the best pose in the complex | complexes |
|---|---|
| medium or better, DockQ >= 0.49 | 17 (42.5%) |
| acceptable only, 0.23 to 0.49 | 16 (40.0%) |
| no correct pose, best < 0.23 | 7 (17.5%) |

No complex in the forty holds a pose above DockQ 0.80 in the example subset. The best single pose measured
is **0.751**, then 0.692, 0.661 and 0.650. By type, **6 of 20** antibody-antigen complexes reach medium
quality or better against **11 of 20** others; with twenty per group that is suggestive rather than
established. These rates are consistent with the supervisor's own estimate that high-quality candidates run
at roughly 10% for protein-protein docking against roughly 30% for predicted monomer-based candidates.

**TMscore must not be used to choose poses.** For the complex it stays high where DockQ is poor: `4f3f_CAB`
scores 0.874 to 0.945 on every pose while its best DockQ is 0.465, and `2aep_AHL` is above 0.49 on all 200
poses while DockQ never exceeds 0.026. The partners themselves are near-native, 0.93 to 0.97 in the archive
examined in detail, so the error lies in how the partners are placed relative to each other, which is what
DockQ measures and TMscore of the complex does not.

## How the collection meets our affinity data

Matching archive names against `affinity_complexes_chainaware.csv` on structure identifier and chain
letters together, never on the identifier alone:

- **401** of the 1,371 identifiers are complexes we hold a measured affinity for; **970** are not.
- Those 401 account for **1,639 of our 8,207** measured complexes, by split **1,526** train, **96**
  validation, **17** test, and by type **1,205** antibody-antigen and **434** other. The 1,205 are
  **58.5% of our 2,060 antibody-antigen complexes**.
- **547** archives match at least one of our complexes; **1,142** match none.
- Pairings where the chain letters agree exactly: **1,010**, against **1,203** agreeing on the identifier
  only, so matching on the identifier alone would be wrong.
- Restricting to an exact chain match and excluding the test split gives **1,009 complexes**. The 17 test
  complexes are recorded in the mapping but must stay out of training, or the leakage-free benchmark is
  lost.

The mapping is at `~/Projects/ppi-data/phase_c/docking_overlap_map.csv`, one row per archive-to-complex
pairing, carrying the split, the complex type, the measured pKd, the recorded mutations and whether the
chains matched exactly.

## The census: which archives hold real poses

Every archive of part one was classified by streaming it only as far as its first decisive entry, which
costs a fraction of a full read. No archive was unclear and none failed.

| form | archives | size |
|---|---|---|
| full, holding a `dock.pdb` | **1,415 (83.8%)** | 2,746.2 GB |
| example only, `run_example` folders | **274 (16.2%)** | 29.7 GB |

The split is exact and follows the identifier: **every archive whose name begins with 2 is in the example
form, and every archive beginning with 3, 4, 5, 7 or 8 is full** - 316, 545, 366, 99 and 89 respectively.
There are no exceptions in 1,689 cases, so this is a property of how the collection was built or
transferred rather than a scatter of damaged files. The example-form archives are also small, 29.7 GB in
total against 2,746.2 GB for the rest, so almost all of the volume is real poses.

Within a full archive the pose count varies by complex: **12,800, 17,800, 18,000, 19,800, 20,000, 28,600
and 28,800** poses were all observed, so nothing should assume a fixed ensemble size. In `5d93_DFE` the
8,755 MB `dock.pdb` holds **18,000 poses** over 112,865,600 atom lines, about 6,270 atoms per pose, and the
poses are delimited by their `REMARK FILENAME` header rather than by `MODEL` records. Each filename recurs
45 times and every one of those 45 occurrences carries a different binding energy, so they are 45 distinct
ensemble members and not duplicates; this was checked before any parser was trusted.

## Do the pose energies predict affinity? Measured, and no

The first use directed by the supervisor was to derive an apparent binding affinity for an interaction by
summing over its poses. It was tested on the complexes where we hold a measured value, by extracting every
pose's energies into one compact table per complex and correlating summaries of those tables against
measured pKd.

On **58 complexes** (33 antibody-antigen, 25 other; measured pKd 5.24 to 12.00; 242 to 825 residues) no
summary carries usable affinity information. A working summary would correlate negatively, since stronger
binding means a more negative energy and a higher pKd.

| summary of a complex's poses | Pearson | Spearman | partial, size held constant |
|---|---|---|---|
| lowest binding energy | 0.093 | 0.052 | 0.119 |
| mean of the ten best poses | 0.056 | 0.014 | 0.078 |
| mean over all poses | -0.135 | -0.142 | -0.125 |
| Boltzmann sum, scale 5 | 0.094 | 0.055 | 0.121 |
| Boltzmann sum, scale 25 | 0.038 | -0.014 | 0.058 |
| lowest binding energy per residue | 0.098 | 0.112 | 0.079 |
| lowest van der Waals term | 0.173 | 0.157 | 0.242 |
| lowest electrostatic term | 0.118 | 0.084 | 0.150 |
| mean buried surface of the ten best | -0.139 | -0.126 | -0.226 |

Everything lies between -0.15 and +0.17 and most of it has the wrong sign. Three further points, each
measured rather than argued:

- **Complex size does not explain the result.** Size against measured pKd is Pearson 0.060, and the partial
  correlations sit on top of the raw ones, so the obvious confound is not the cause.
- **An earlier apparent signal was noise.** On the first 14 complexes the buried surface area of the ten
  best poses reached -0.365 Pearson and -0.477 Spearman; at 58 complexes it falls to -0.139 and -0.126. It
  was a small-sample artefact and is not reported as a finding.
- **The two complex types disagree in sign**, -0.162 for antibody-antigen against +0.290 for the others on
  the lowest binding energy, so pooling them concealed nothing useful.

The energies are force-field interaction energies, not free energies. Across the 18,000 poses of one
complex they run from -271.73 to +71.02 with 13.4% positive, and best-pose values across complexes run
from about -214 to -603. Values of that magnitude cannot be read as binding free energies, which sit
around -5 to -20 kcal/mol. A further consequence is that a physical Boltzmann weighting at room
temperature would be dominated entirely by the single lowest pose, which is why several scales were tested.

The conclusion is that this use does not work on the data as it stands, at a sample size large enough to
say so. It does not follow that the poses are worthless, only that a summary of their energies is not an
affinity.

## How the collection is to be used

**Not as input to the simulation route.** The supervisor is explicit that these structures should not go
into molecular simulation: the simulation is too costly for them, and the docked structures are of lower
quality than predicted-monomer candidates. An earlier reading in this project, that the overlap with our
measured complexes would let us test simulation on predicted structures, is therefore withdrawn on his
instruction.

Three uses were directed instead. The first has now been tested and does not work; the second is the one
to build on.

1. **An apparent binding affinity per interaction, from the poses we already hold.** Tested and
   **negative** on 58 complexes with measured values, as set out above. No summary of a complex's pose
   energies tracks its measured affinity, and the result is not explained by complex size. Not pursued
   further unless the quantity can be recalibrated against measurement by some other route.
2. **The force-field components as auxiliary learning targets.** Untouched by the negative result above,
   because it asks a different question: whether a model can learn to reproduce these quantities from
   sequence, not whether they predict affinity. Their value is as structural supervision on proteins for
   which we hold no structures, and they fit the multi-task stage alongside the kinetic and stability
   targets already identified. **This is the recommended next piece of work.**
3. **Fragment-level interaction learning.** Cutting the complexes into subcomponents and learning fragment
   interactions, an approach reported in the literature for experimental structures, to be explored.

The stated aim behind all three is to use as much data as possible, synthetic and experimental together, to
improve the architecture.

## Numbers at a glance

- Part one: 1,689 archives, 2,775.9 GB, 27 MB to 6,365 MB, average 1,683 MB, 1,371 distinct identifiers;
  about one fifth of a set that will exceed 12 TB compressed and 40 TB as PDB files.
- Poses: more than 6,000 per complex in general, in `dock.pdb`, with `ref.com.pdb` as the experimental
  reference; the `run_example` folders hold 100 poses per run as an example of the protocol.
- Overlap: 401 identifiers measured, 970 not; 1,639 of our 8,207 complexes (1,526 / 96 / 17 by split);
  1,205 antibody-antigen, 58.5% of ours; 547 archives matched, 1,142 unmatched.
- Chain agreement: 1,010 exact pairings against 1,203 identifier-only; 1,009 complexes in train and
  validation with an exact chain match.
- Quality on the example subset, 40 complexes: 17 medium or better, 16 acceptable only, 7 with no correct
  pose; none above 0.80; best pose anywhere 0.751; by type 6 of 20 against 11 of 20.
- Census of all 1,689: 1,415 full archives (83.8%) holding 2,746.2 GB, 274 example-only (16.2%) holding
  29.7 GB; the split follows the identifier exactly, every name beginning with 2 being example-form.
- Poses per full archive: 12,800 to 28,800 observed; one 8,755 MB `dock.pdb` held 18,000 poses over
  112,865,600 atom lines; each pose name recurs 45 times with 45 distinct energies, so no duplication.
- Pose energies against measured affinity, 58 complexes: every summary between -0.15 and +0.17 Pearson,
  most with the wrong sign; size against pKd 0.060; partial correlations unchanged; the 14-complex
  buried-surface signal of -0.365 fell to -0.139.
- Per-pose quantities available at no compute cost: gas-phase interaction terms, desolvation energy,
  internal energy of the free molecules and of the complex, binding energy, buried surface area.

## Reproduce

From `/home/zaman/Projects/multimodal-ppi` in the `esmc` environment, each run submitted to a processor
node with `srun` and never on the login node:

    python phase_c/docking_overlap.py          # counts the overlap, job 597128
    python phase_c/docking_match.py            # writes docking_overlap_map.csv, job 597129
    python phase_c/docking_quality_sample.py   # 10 archives, job 597152
    python phase_c/docking_quality_wide.py     # 41 archives, job 597580

Outputs under `~/Projects/ppi-data/phase_c/`: `docking_overlap_map.csv`, `docking_quality_sample.csv`,
`docking_quality_wide.csv` and `docking_quality_notes.txt`. The archive name list used by the first two is
`~/Projects/ppi-data/docking_sample/docked001_filelist.txt`. The scripts read the shared collection in
place and write nothing into it. The wider quality run decompresses about seventy gigabytes as it streams
and takes tens of minutes; the others take seconds.

The pose work added these, all run on processor nodes:

    python phase_c/read_dock_pdb.py            # poses and REMARK fields of one dock.pdb, job 600805
    python phase_c/dock_energies.py            # every pose of one complex, job 600809
    python phase_c/dock_energies_batch.py      # 20 complexes in parallel, job 600831
    python phase_c/dock_energies_batch2.py     # widened to 80, job 600836
    python phase_c/dock_energy_correlate.py    # first correlation, n 14, job 600835
    python phase_c/dock_energy_correlate2.py   # correlation with size control, n 58, job 600841
    python phase_c/docking_layout_census.py    # all 1,689 archives classified, job 600842

Their outputs, all under `~/Projects/ppi-data/phase_c/`: `dock_energies/` holding one table per complex,
`dock_energies_5d93_DFE.csv`, `dock_energy_summary.csv`, `dock_energy_summary2.csv`,
`dock_energy_correlation.csv`, `dock_energy_correlation2.csv` and `docking_layout_census.csv`.

Still to measure, in order: whether the energy components and the buried surface area can be learned from
sequence, which is the auxiliary-target question; the recomputed DockQ from `dock.pdb` against
`ref.com.pdb` on a sample, now that the real poses are located; and whether the 274 example-form archives
are to be replaced in a later transfer part, which only the collection's authors can answer.

The proposal was updated for this direction (Word master
`19. Research_Proposal_PPI_v20 (docking data direction) .docx`, mirror `docs/PROPOSAL.md` v20), together
with `docs/PHASE_C_DATA_ENGINE.md` revision 2 and `docs/ROADMAP.md` revision 3.
