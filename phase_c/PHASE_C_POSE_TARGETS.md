# Phase C - per-structure interaction energies as auxiliary targets

**Author:** Khalid Zaman, Research Assistant Professor (RAP). **Supervisor:** Prof. Zhaoxi Sun, SUAT.

## 1. Purpose

This block answers the supervisor's direction of 2026-12-21: "is there a better
approach for the usage plan, such as studying the interaction energies of each
structure? Because using only exponential summation results in very low
information utilization - so much T-information is used to derive just a few
numbers."

It replaces the one apparent-affinity number per complex with a per-complex
description of the distribution of every force-field term the docking carries.
The apparent affinity itself was tested against measurement and failed as an
affinity label (best Pearson -0.175 over 274 complexes, against -0.100 for the
single best pose); that result is recorded in PHASE_C_LAMBDA_CALIBRATION.md and
is not revisited here. Nothing in this block claims to predict affinity.

## 2. Input

The four extracted pose tables under ~/Projects/ppi-data/phase_c/:
dock_energies (part 1, 1,415 complexes), dock_energies_small (part 1 small form,
274), dock_energies_004 (980 extracted of 981) and dock_energies_005 (1,088).
Together 3,758 rows, 70,783,362 poses, reducing to 3,755 distinct complexes over
2,962 distinct PDB codes once duplicates are removed.

## 3. What is kept, and the evidence for it

A probe (phase_c/pose_target_probe.py, job 676470) read two complexes from each
folder and recomputed every candidate summary on two halves of the same
complex's poses. A summary that moves between two halves of one complex is not a
property of that complex and cannot be learned from its sequence.

| Candidate | Decision | Evidence |
|---|---|---|
| Single best pose | Excluded as a target, kept as a diagnostic | Half-split drift 0.275 on vdw and 0.239 on desolvation for 3a67_YLH, 0.276 on buried surface for 7mww_EHL, against 0.002 to 0.03 for the percentile summaries of the same terms |
| 1st-percentile tail | Kept | Drift 0.00 to 0.03 on the 20,000-pose complexes |
| Mean of the tail 1 per cent | Kept | Drift 0.00 to 0.03 on the same complexes |
| Median | Kept | Drift 0.00 to 0.02, the most stable of all |
| Interquartile spread | Kept | Drift 0.00 to 0.03 on large complexes |
| total | Excluded | Largely the sum of vdw, elec and air: -447.31 against elec -433.50 on 3a67_YLH, median -125.09 against -110.36. Keeping both double-counts the same signal, and the collection-wide correlation of total with elec is 0.953 |

A correction is recorded rather than removed. The probe's summary lines showed
every air figure as 0.00 and air was first excluded as unpopulated. The
per-complex counts then showed 9,071 of 28,800 poses carrying a non-zero air
value on 3a67_YLH and 12,691 on 3a6b_YHL, about one pose in three. Air is a
restraint-violation penalty bounded below by zero, so its low tail and its
median are structurally zero and the information sits in the high tail. It was
reinstated and is measured from the high end.

## 4. The target definition

For each complex and each of seven terms - vdw, elec, air, desolvation, binding,
buried_surface and internal_diff - four numbers are recorded:

- tail1: the 1st percentile at the informative end of that term.
- mean_tail1pct: the mean of the most extreme 1 per cent at that end.
- median: the median over all usable poses.
- iqr: the interquartile spread.

The informative end is the low end for vdw, elec, desolvation, binding and
internal_diff, and the high end for buried_surface (more surface buried is a
larger interface) and for air (a larger penalty is the informative case). The
names carry "tail" rather than "best" for that reason.

internal_diff is the internal energy of the complex minus that of the free
molecules. The two internal energies correlate 1.000 with each other and about
0.17 with everything else over the whole collection, so only their difference
can carry interface information.

No new formula is introduced. Percentiles, trimmed means and the interquartile
range are standard descriptive statistics and are used here with no modification.

## 5. Rules applied

- Missing buried surface. The extraction writes exactly -999999.000 where the
  value is absent, on 35,521 poses (0.050 per cent) spread over 3,167 complexes
  with none fully affected. It is treated as missing for that one value and the
  pose is kept for every other term. The count per complex is written as
  bsa_missing so the gap stays visible.
- Clash poses. A pose with vdw above 100 or binding above 1000 is dropped
  entirely: 89 and 73 poses respectively in the whole collection. These are
  atoms driven into one another, not docking outcomes, and they would dominate
  any mean or spread.
- Mildly positive energies are kept. A repulsive pose is a real docking outcome;
  removing the 1.17 per cent with positive vdw would make every complex look
  better than it is.
- Duplicates. A complex name met twice is taken from the first source in the
  order part 1, part 1 small form, part 4, part 5. 7x08_AHL and 7x08_BIM are the
  only cases.
- Splitting. The PDB code is written in its own column, because 3,755 complexes
  carry only 2,962 codes and a split on the complex name would place the same
  structure on both sides of the division.
- Naming trap, found here. Three complexes carry no underscore: 7zr7ADE,
  7zr7BHL, 7zr7CFG. Taking the name before the first underscore gave 2,964 codes
  instead of 2,962. The code is therefore the first four characters. Anything
  that later reads chain letters out of these names must handle both forms.

## 6. The runs

| Job | What | Result |
|---|---|---|
| 676470 | probe, 2 complexes per folder | 64 rows, the drift table of section 3 |
| 676471 | build test, 3 per folder | 12 complexes, 11 codes, 0 failures |
| 676472 | build test after air was reinstated | air tail 25.8 to 103.9, median 0 except 2a1a_AB |
| 676476 | full build, before the code fix | 3,755 complexes, 2,964 codes, 0 failures, 6 m 57 s |
| 676477 | full build, final | 3,755 complexes, 2,962 codes, 0 failures |

Output: ~/Projects/ppi-data/phase_c/pose_targets.csv, 3,756 lines with the
header, 36 columns, 1,003 KB. Script phase_c/pose_targets.py, job script
phase_c/pose_targets.sh, both reading LIMIT and TARGET_OUT from the environment.

## 7. Verification

- 3,755 rows and 2,962 distinct PDB codes, both agreeing with the independent
  census in all_complexes_census.csv.
- No row carries an empty target.
- vdw_tail1 runs -81.09 to -21.03, mean -45.45, so no clash survived.
- buried_surface_tail1 runs 699.99 to 2,900.74, positive throughout, the
  physical range of a protein-protein interface.
- Source counts 1,415 + 274 + 980 + 1,086 = 3,755.
- Small-form pose counts: 262 complexes at 800 poses, 11 at 1,600 (archives
  holding both docking runs) and 1 at 600, which is 227,800 poses, matching the
  small-form extraction exactly.

## 8. Limitations

- The 274 small-form complexes are measurably noisier. Their half-split drift is
  two to five times that of the 20,000-pose complexes (spread drift 0.13 to 0.23
  against 0.00 to 0.03). They are kept, and the pose count is in the table so
  training can weight them down rather than treat them as equal evidence.
- Air is partly a property of the docking protocol, being the penalty for
  violating the restraints that run imposed, not only of the complex. It is a
  legitimate target but should carry a low weight and be labelled as such.
- Relative drift is misleading where a median sits near zero. Desolvation shows
  a median drift of 0.107 and 0.240 on two complexes whose median desolvation is
  about +0.5; this is the small denominator, not instability.
- These are force-field interaction energies in the docking program's own units,
  not binding free energies, and not affinities.

## 9. References

- Supervisor's direction, group message of 2026-12-21, quoted in section 1 and
  held verbatim in GROUP_MESSAGES_LOG.md.
- Vangone et al. (2017) on the composition of the docking score, and Kastritis &
  Bonvin (2010) on docking score against measured affinity (r = -0.32 to 0.18),
  both verified against the source in PHASE_C_APPARENT_AFFINITY.md.
- PHASE_C_LAMBDA_CALIBRATION.md, this project, for the negative apparent-affinity
  result that motivates this block.
- pose_term_stats.csv and pose_quality_by_complex.csv, this project, for the
  collection-wide term correlations and the sentinel and clash counts.

## 10. Reproduce

    LIMIT=3 TARGET_OUT=pose_targets_test.csv sbatch phase_c/pose_targets.sh
    sbatch phase_c/pose_targets.sh
