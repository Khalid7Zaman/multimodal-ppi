# TriWeave Phase C: the docking batch, first inspection

**Author:** Khalid Zaman, Research Assistant Professor (RAP).  **Supervisor:** Prof. Zhaoxi Sun, SUAT.
**Project:** TriWeave (multimodal-ppi).  Phase C, block three.

The supervisor's group made a large docking collection available, the first part of which now sits on the
cluster. This is the first examination of it: what an archive holds, how much of it overlaps the data we
already hold labels for, and how good the candidate structures actually are. Everything below is measured,
on the sample sizes stated. No figure is carried over from description or recollection.

## What arrived

Part one is at `/data/public/ppi_data/ppi_docked001`, world-readable, written under another account, with
further parts still being transferred. It holds **1,689 archives**, one per complex, named
`<pdb>_<chains>.tar.gz` or `<pdb>.tar.gz`, totalling **2,775.9 GB**: smallest 27 MB, largest 6,365 MB,
average 1,683 MB. The names resolve to **1,371 distinct structure identifiers**, so some structures appear
more than once under different chain selections.

A 50 MB archive of the same collection was also copied to `~/Projects/ppi-data/docking_sample/` to learn
the layout before the shared folder was announced. The copy is kept, but all further work reads the shared
folder in place; nothing of this collection belongs on a laptop, where the largest single archive would
exceed the free space available.

## What one archive contains

Taking `2bse_AE` apart, 2,437 entries:

- At the top, reference structures for each partner and for the complex, `ref.i.pdb`, `ref.j.pdb`,
  `ref.com.pdb`, with matching `SS_list` files.
- Two docking runs, `run_example` and `run_example2`, of 1,630 and 800 entries.
- Per run, **100 candidate poses** as PDB files in several families (`Single_*_w.pdb`,
  `tail_single_*_w.pdb`, `Singlefit_*.pdb`, `tail_singlefit_*.pdb`), each `Singlefit` pose paired with a
  `.contacts` file, plus `Contacts.*.dat` tables.
- The protocol files of a CNS-based restrained docking with a water-refinement stage: `iteration.cns`,
  `file.cns`, `ambig.tbl`, `unambig.tbl`, `file.list`, `file.nam`, water files, and HADDOCK scoring files
  `HADDOCK.it1.1` and `HADDOCK.water.1`.
- A `feature/` folder holding one value per pose across dozens of score terms for the complex and for each
  partner separately (`score.ddg.com.dat`, `score.interface.i.dat`, `score.soft_rep.com.dat`,
  `score.talaris2014_cst.com.dat` and many more), together with `DockQ.dat` and `TMscore.dat` for the
  complex and `AF.i.TMscore.dat` / `AF.j.TMscore.dat` for the partners.
- The `results/DockQ.dat` files are empty, 0 bytes; the usable DockQ values are those in `feature/`.

So each complex arrives as a candidate ensemble with per-pose features and the true quality of every pose.
That is the shape of a pose-ranking and quality-assessment dataset, not a set of affinity values.

## How it meets our affinity data

Matching the archive names against `affinity_complexes_chainaware.csv` on structure identifier and chain
letters together, never on the identifier alone:

- **401** of the 1,371 identifiers are complexes we hold a measured affinity for; **970** are not.
- Those 401 account for **1,639 of our 8,207** measured complexes, by split **1,526** train, **96**
  validation, **17** test, and by type **1,205** antibody-antigen and **434** other. The 1,205 are
  **58.5% of our 2,060 antibody-antigen complexes**.
- **547** archives match at least one of our complexes; **1,142** match none.
- Pairings where the chain letters agree exactly: **1,010**, against **1,203** that agree on the identifier
  only. The chain selection used for docking therefore differs from the measured one often enough that
  matching on the identifier alone would be wrong.
- Restricting to an exact chain match and excluding the test split gives **1,009 complexes**. This is the
  pool any calibration work may legitimately draw from. The 17 test complexes are recorded in the mapping
  but must stay out of training, or the leakage-free benchmark is lost.

The mapping is written to `~/Projects/ppi-data/phase_c/docking_overlap_map.csv`, one row per
archive-to-complex pairing, carrying the split, the complex type, the measured pKd, the recorded mutations
and whether the chains matched exactly.

## Pose quality, measured

Pose quality is read from `feature/DockQ.dat`, on the standard scale: below 0.23 incorrect, 0.23 to 0.49
acceptable, 0.49 to 0.80 medium, above 0.80 high.

A first sample of **9 complexes** confirmed the per-run structure: exactly 100 poses per run, two runs per
complex. Across those 9, the best pose reached 0.714; six held at least one medium pose; one reached
acceptable only; and two held nothing correct at all, best 0.026 and 0.054.

A wider sample of **41 archives**, twenty antibody-antigen and twenty other drawn evenly across the usable
pool plus one deliberately included case, gave DockQ for **40**:

| verdict on the best pose in the complex | complexes |
|---|---|
| medium or better, DockQ >= 0.49 | 17 (42.5%) |
| acceptable only, 0.23 to 0.49 | 16 (40.0%) |
| no correct pose, best < 0.23 | 7 (17.5%) |

**No complex in the forty holds a pose above DockQ 0.80.** The best single pose measured anywhere is
**0.751**, then 0.692, 0.661 and 0.650. Where a medium pose exists it is rare within its pool, between one
and ten poses out of the two hundred in the two runs.

By type: **6 of 20** antibody-antigen complexes reach medium quality or better against **11 of 20** others,
and 4 against 3 hold nothing correct. Antibody-antigen is the harder group. With twenty per group this is
suggestive rather than established.

**TMscore must not be used to choose poses.** For the complex it stays high where DockQ is poor: `4f3f_CAB`
scores 0.874 to 0.945 on every pose while its best DockQ is 0.465, and `2aep_AHL` is above 0.49 on all 200
poses while DockQ never exceeds 0.026. The partners themselves are modelled near-natively, 0.93 to 0.97 in
the archive examined in detail, so the error lies in how the partners are placed relative to each other,
which is exactly what DockQ measures and TMscore of the complex does not.

## One archive with a different layout

`5d93_DFE.tar.gz`, 1,867 MB, holds only **8 entries**: the reference structures, the `SS_list` files and a
single `dock.pdb`. It carries no `run_example` folder, no `feature/` folder and no DockQ file, so its
docking result appears to be one file that was not post-processed in the way the others were. Its contents
beyond the names have not been examined, and how many such archives the collection holds is not yet known.
Any program that walks this collection must therefore tolerate a missing `feature/` folder rather than
assume the common layout.

## What this means

The collection serves the project in two ways, and one of them is not the way first assumed.

**It is not a source of structures for complexes whose affinity we know.** Those complexes come from the
PDB, so their experimental structures already exist, and a simulation on them would use the native
structure rather than a predicted pose.

**It is the way to measure what predicted structures cost us.** For the 1,009 overlapping complexes we hold
the native structure, a pool of predicted poses of known quality, and the measured affinity. Running the
simulation on a good pose and on the native structure, and comparing both against measurement, measures
directly how much accuracy a predicted complex costs. That question decides whether the simulation route
can ever be extended to the 224,139 candidate pairs, which have no structures at all. Without it, simulated
affinity labels remain confined to complexes that already have structures.

**It is a pose-selection dataset in its own right.** Dozens of per-pose score terms with DockQ as the answer
is a ranking problem with supervision already attached, and the quality distribution above shows the
problem is real: in nearly half the complexes a usable pose exists but is rare inside its own pool. This
also connects to the interface head of the model, which is at present trained on experimental structures
only.

Two limits on any use. Nothing in the sample reaches high quality, so a simulated value computed on these
poses carries the error of an approximate structure, and for roughly one complex in six no usable pose
exists at all; those complexes must be identified and excluded rather than simulated blindly.

## Numbers at a glance

- Part one: 1,689 archives, 2,775.9 GB, 27 MB to 6,365 MB, average 1,683 MB, 1,371 distinct identifiers.
- One archive examined in full: 2,437 entries, two runs, 100 poses per run.
- Overlap: 401 identifiers measured, 970 not; 1,639 of our 8,207 complexes (1,526 / 96 / 17 by split);
  1,205 antibody-antigen, 58.5% of ours; 547 archives matched, 1,142 unmatched.
- Chain agreement: 1,010 exact pairings against 1,203 identifier-only; usable pool 1,009 complexes,
  train and validation only.
- Quality, 40 complexes: 17 medium or better, 16 acceptable only, 7 with no correct pose; none above 0.80;
  best pose anywhere 0.751.
- By type: 6 of 20 antibody-antigen reach medium or better, against 11 of 20 others.
- One archive of 41 carries no DockQ file and a different internal layout.

## Reproduce

From `/home/zaman/Projects/multimodal-ppi` in the `esmc` environment, each run submitted to a processor
node with `srun` and never on the login node:

    python phase_c/docking_overlap.py          # counts the overlap, job 597128
    python phase_c/docking_match.py            # writes docking_overlap_map.csv, job 597129
    python phase_c/docking_quality_sample.py   # 10 archives, job 597152
    python phase_c/docking_quality_wide.py     # 41 archives, job 597580

Outputs under `~/Projects/ppi-data/phase_c/`: `docking_overlap_map.csv`,
`docking_quality_sample.csv`, `docking_quality_wide.csv` and `docking_quality_notes.txt`. The archive name
list used by the first two is `~/Projects/ppi-data/docking_sample/docked001_filelist.txt`. The scripts read
the shared collection in place and write nothing into it. The wider quality run decompresses about seventy
gigabytes as it streams and takes tens of minutes; the others take seconds.
