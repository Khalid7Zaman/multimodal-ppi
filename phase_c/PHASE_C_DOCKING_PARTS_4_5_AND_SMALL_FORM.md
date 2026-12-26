# Phase C - docking pose-energy extraction: parts 4 and 5, and the small-form archives

**Author:** Khalid Zaman, Research Assistant Professor (RAP). **Supervisor:** Prof. Zhaoxi Sun, SUAT.

## 1. Purpose

This document records the completion of pose-energy extraction over the docking
collection beyond part 1, and the recovery of a group of archives in part 1 that
the original batch extractor excluded by design.

## 2. The collection as held on the cluster

Under /data/public/ppi_data/:

| Folder | Archives | Size | State |
|---|---|---|---|
| ppi_docked001 | 1,689 | 2.8 TB | complete |
| ppi_docked002 | 1,109 | 2.1 TB | incomplete upload, source disk has bad sectors |
| ppi_docked004 | 981 | 1.7 TB | complete |
| ppi_docked005 | 1,088 | 2.0 TB | complete |

disk3_copy holds 3 files (17 MB) and is not a part 3. No part 3 exists on the
cluster. docked002_rescue is an abandoned recovery attempt.

## 3. Parts 4 and 5

dock_energies_batch.py was generalised so that the source and output directories
are read from the environment variables DOCK_SRC and DOCK_OUT, with the previous
part 1 paths kept as defaults. No copy of the script was made.

Both parts have the same internal layout as part 1: one concatenated dock.pdb per
complex, 400 distinct pose filenames, HADDOCK-style REMARK energy terms. The
per-complex files are about three times larger than part 1, with dock.pdb between
9 and 13 GB, giving roughly 50 to 66 seconds per complex.

Three-complex tests passed on both parts before the full runs.

Full runs, both on cpu04_192, each preceded by about two days queued behind
higher-priority work:

| Part | Job | Complexes | Poses | Elapsed | Failures |
|---|---|---|---|---|---|
| 4 | 675260 | 981 | 19,193,913 | 10 h 39 m | 1 |
| 5 | 675265 | 1,088 | 21,852,439 | 12 h 08 m | 0 |

Output in ~/Projects/ppi-data/phase_c/dock_energies_004/ and dock_energies_005/,
each with a summary.csv written at the end of the run. No complex had a missing
binding energy.

### 3.1 The one failure

7xst_BJK in part 4 failed with "unexpected end of data". The archive is
1,465,121,629 bytes, the same size as its sibling 7xst_ADE, so nothing was
truncated in transfer. gzip -t confirms "unexpected end of file" with exit code
1, so the compressed data itself is damaged at the source. The complex is
dropped, leaving 980 usable in part 4. This is the second data fault traced to
the same source, after the part 2 disk.

## 4. The small-form archives in part 1

Part 1 holds 1,689 archives but only 1,415 were processed. The cause is the
selection rule in dock_energies_batch.py, which keeps only archives whose name
does not begin with the character "2" and reports them as full-form archives.
The excluded 274 are 80 to 160 MB rather than about 2.4 GB.

Inspection showed they are not damaged and not a reduced copy. They are complete
HADDOCK runs stored in a different layout, with the refinement stages separate,
the restraint tables, file.list score files holding 200 ranked poses per run, and
DockQ.dat quality scores against a reference structure. The pose files sit under
run_example or run_example2, then Single7 or tail_single7, then
run1/structures/it1 and its water subdirectory. Each archive holds 800 pose
files, 200 per run across four runs, and 400 distinct pose filenames.

Critically, every pose PDB carries the same REMARK header fields the large
archives provide: total, vdw, elec, air, desolvation energy, internal energy of
the free molecules and of the complex, binding energy, and buried surface area.
The extracted columns are therefore identical.

The same name filter applies to parts 4 and 5, but neither contains any archive
whose name begins with "2", so nothing was excluded there.

## 5. The small-form extractor

phase_c/dock_energies_small.py reads the same DOCK_SRC and DOCK_OUT variables and
selects exactly the archives the batch extractor skips. It walks the pose PDB
files inside each archive, parses the REMARK header of each, and writes one CSV
per complex with the same columns as the large-archive extraction. dock_pdb_mb is
left blank, since there is no single pose file. Output goes to a separate
directory so existing results cannot be overwritten.

A three-complex test (job 676100) and the full run (job 676101) both ran on
cpu01_96_short. The full run took about eight minutes:

| Complexes | Poses | Per complex | Failures | Missing binding |
|---|---|---|---|---|
| 274 | 227,800 | 800 | 0 | 0 |

Output in ~/Projects/ppi-data/phase_c/dock_energies_small/.

## 6. Position after this work

| Source | Complexes | Poses |
|---|---|---|
| Part 1, large form | 1,415 | 29,509,210 |
| Part 1, small form | 274 | 227,800 |
| Part 4 | 980 | 19,193,913 |
| Part 5 | 1,088 | 21,852,439 |
| Total | 3,757 | 70,783,362 |

Part 2 remains incomplete and only its uploader can resume it.

## 7. Operational notes

- All output CSVs use Windows line endings. A comparison such as $12=="ok" fails
  on every row unless the carriage return is stripped first.
- In summary.csv the status is the twelfth column, not the second.
- Job logs are written to ~/Projects/ppi-data/phase_c/logs/.
