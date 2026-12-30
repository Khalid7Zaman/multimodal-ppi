# Phase C - joining the docking targets to the experimental affinity table

**Author:** Khalid Zaman, Research Assistant Professor (RAP). **Supervisor:** Prof. Zhaoxi Sun, SUAT.

## What was joined

`affinity_complexes_chainaware.csv` holds 8,207 experimental complexes with pKd,
chain sides, sequences and their own split. The docking collection holds 3,461
usable complexes with 28 interaction-energy targets. Joining them lets one model
learn from measured affinities and docking energetics together.

## Why the join is on the PDB code and chains, not on sequences

1,609 experimental complexes share a PDB code with a docking complex, but only
**17** share an exact sequence. The reason is the one documented in the chain
resolver: docking sequences are read from crystal coordinates, so disordered
residues and tags are absent, while the experimental sequences come from the
databases. The same structures are in both sets; their sequences are written
differently. An exact-sequence join is therefore useless here.

The join key is the **PDB code plus the chain identifiers**, requiring the
experimental chains to be among the docking complex's chain letters. Chain-length
agreement is recorded as a quality grade, not used as a filter, because a
mismatch of 50-70 residues on a long chain is unmodelled loops rather than a
different protein.

| match quality | rows |
|---|---|
| close (all chains within 20 residues) | 886 |
| loose (within 80) | 76 |
| weak (over 80) | 36 |
| chain count differs | 2 |

295 of the matched structures could not be used because the docking complex name
carries no chain letters.

## Safety check against the original table

**Zero** experimental test sequences appear in our training set. This confirms the
earlier leakage screen independently, against the affinity table itself rather
than against the derived test-identifier list.

## Labels

1,000 experimental rows map onto 393 distinct docking complexes. 550 rows are
wild-type and they cover all 393, so excluding mutants costs no structures -
a mutant's affinity must never be attached to a wild-type structure.

Per complex the wild-type measurements are reduced to their median:
`phase_c/docking_affinity_labels.csv`, 393 rows, columns complex, pdb_code,
docking_split, split_group, pKd_median, pKd_n, pKd_spread, best_match_quality,
affinity_methods, exp_keys. pKd ranges 5.17 to 12.00, median 8.54. By split, counted per complex:
**254 train, 54 validation, 85 test** (393 in all), behind them 550 wild-type
measurements. Per complex the best match quality is close for 363, loose for 26,
weak for 3 and differing chain count for 1.

A caution on counting: 346 / 76 / 128 is the number of wild-type ROWS per split,
which sums to 550, not the number of complexes. Count complexes, not rows.

Of the 156 complexes with more than one measurement, the median and 90th-percentile
disagreement are both 0.00 pKd; three exceed 1.0 and one reaches 2.24. A median of
exactly zero means most repeats are the same measurement recorded twice rather than
independent replicates, so this shows the join introduces no contradictions - it is
**not** evidence about experimental precision, which remains unquantified.

## Next

Train on the combined set, or extend the teacher ensemble first.
