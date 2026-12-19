# Phase C — Exponential-sum apparent affinity from docking pose ensembles

**Author:** Khalid Zaman, Research Assistant Professor (RAP). **Supervisor:** Prof. Zhaoxi Sun, SUAT.

---

## 1. Purpose

The part 1 docking extraction produced, for each of 1,415 complexes, a per-pose
table of docking energies (29,509,210 poses in total). This block collapses each
complex's pose ensemble into a single scalar label, the *apparent affinity*,
using an exponential (Boltzmann-type) sum over the pose energies rather than
taking only the single best-scoring pose.

Input:  /home/zaman/Projects/ppi-data/phase_c/dock_energies/
Output: /home/zaman/Projects/ppi-data/phase_c/apparent_affinity/
Script: /home/zaman/Projects/ppi-data/phase_c/apparent_affinity.py

Per-pose columns: pose_index, filename, run, total, vdw, elec, air,
desolvation, internal_free, internal_complex, binding, buried_surface.

---

## 2. The formula

For a complex with poses i = 1 ... N and pose energies E_i:

    S(lam) = -(1/lam) * ln[ (1/N) * sum_i exp(-lam * E_i) ]

This is the Zwanzig exponential-average identity [R1]. If, and only if, E_i
were a physical free energy in kcal/mol, then lam = 1/(k_B T) and S would be a
free energy. Section 3 shows that condition does not hold here.

Properties, for any lam > 0:

* S -> min_i E_i as lam -> infinity (one pose dominates)
* S -> mean_i E_i as lam -> 0
* min_i E_i <= S(lam) <= mean_i E_i always

So S interpolates between "best pose only" and "plain average", and lam sets
where on that line the label sits.

**Normalisation.** The 1/N factor is included, because pose counts differ
between complexes and without it a complex would score better merely for having
been sampled more. The un-normalised value is also written out, as s_unnorm.

**Positive (unfavourable) energies.** Kept, neither clipped nor removed.
exp(-lam E) for positive E is a small weight, which is the correct behaviour.

**Numerical safety.** Evaluated with the most favourable pose factored out, so
every exponential argument is <= 0 and overflow is impossible; underflow of
negligible terms to zero is harmless [R2]. The implementation was cross-checked
against an independent high-precision evaluation and agreed to six decimals.

**Diagnostics per complex and per lam:** n_poses, e_min, e_max, e_mean, s_norm,
s_unnorm, gap = s_norm - e_min, w_top (weight of the best pose) and
n_eff = (sum w)^2 / sum w^2, the effective number of contributing poses [R3].
n_eff = 1 means the label is the best pose under another name; n_eff ~ N means
it is the plain mean.

---

## 3. The energy scale — measured, not assumed

The per-pose energies are HADDOCK-style terms. The HADDOCK score is a weighted
sum of force-field and empirical terms [R4], and its authors state that it is in
**arbitrary units** and **cannot be used to predict binding affinity** [R5].
Independently, docking scoring functions benchmarked against measured affinities
gave correlation coefficients between -0.32 and 0.18 [R6].

Consequences, all of them acted on:

1. The scores are **not** kcal/mol free energies. Observed magnitudes confirm
   this: raw binding minima run to about -681, an order of magnitude beyond
   any real protein-protein interaction.
2. Therefore **lam is not fixed to 1/(k_B T)**. It is a scanned hyperparameter,
   reported with the results and to be fixed by calibration against the MM/GBSA
   affinity labels. The value for T = 298.15 K (lam = 1/0.59248, from
   R = 0.0019872 kcal/mol/K) is retained in the scan only as a labelled
   reference point.
3. Output columns are named s_norm / s_unnorm, not kcal/mol. No number in
   this block is presented as a measured binding free energy.

### 3.1 The physical temperature is degenerate — measured

Pose clustering, complex 3b2u_ALH, 28,800 poses: **1** pose within 1 unit of the
best, 2 within 5, 3 within 20, 21 within 50.

Across all 1,415 complexes at lam = 1/0.59248 the mean n_eff is 1.2 and the
**maximum over the whole dataset is 4**. So at the physical temperature at most
four poses out of 20,000-57,000 ever carry any weight. Fixing lam to the
physical value would discard the entire ensemble for every complex in the
dataset. This is the empirical justification for the scanned-lam design.

---

## 4. Two pose-energy definitions

The script takes --energy binding or --energy haddock.

| definition | formula |
|---|---|
| binding | the raw binding column, electrostatics unscaled |
| haddock | 1.0*vdw + 0.2*elec + 1.0*desolvation, the published CAPRI-stage HADDOCK score [R4] |

### 4.1 Why the second definition exists

The complexes with the lowest n_eff are not corrupted data: n_eff falls smoothly
as e_min deepens while e_mean stays normal, which is a graded physical
pattern rather than a single wild value. The extreme case is **3njp_AB**
(n_eff 2.51 at 1/lam = 50; e_min -681.388, e_mean -80.39). Its best pose has:

    vdw -44.02 | elec -850.12 | air +153.05 | desolvation +36.02 | BSA 2973

Electrostatics is nineteen times the van der Waals term; the restraint-violation
energy is large; desolvation is unfavourable. Every other term says the pose is
wrong, and the unweighted sum overrides them because the unscreened Coulomb
number is so large. This is a known weakness of the raw sum, and the remedy is
the HADDOCK authors' own 0.2 weight on electrostatics [R4] — cited, not invented
here.

Under the weighted definition the same complex's top poses become -178.0 and
-131.8, the best-to-second gap falls from 183 to 46 units, and the pose with the
best van der Waals term (-72) and the largest buried surface (3,119) rises to
-168.5, i.e. a physically sensible ranking.

**Policy: both definitions are computed and kept. No pose and no complex is
deleted, and no ad hoc cap is applied.**

---

## 5. Results

Both runs: 1,415 complexes processed, 0 failures, 29,509,210 poses — the pose
total matches the docking extraction exactly, so no complex was skipped,
truncated or double-counted. Output files hold 9,905 rows each
(1,415 complexes x 7 lam values), with no unreadable pose energies.

Effective pose count n_eff by lam:

| 1/lam | binding: mean / min / max | haddock: mean / min / max |
|---|---|---|
| 0.59248 | 1.2 / 1 / 4 | 1.3 / 1 / 8.14 |
| 5 | 2.0 / 1 / 15.1 | 13.9 / 1 / 169.8 |
| 10 | 4.4 / 1 / 44.3 | 475.2 / 1.003 / 3,797 |
| 20 | 47.5 / 1 / 997 | 7,014.6 / 17.09 / 22,070 |
| 50 | 4,010 / 2.51 / 14,150 | 17,957.7 / 8,335 / 50,490 |
| 100 | 14,402 / 5,026 / 40,810 | 20,131.8 / 9,441 / 55,850 |
| 200 | 19,224 / 8,952 / 53,610 | 20,676.8 / 9,713 / 57,170 |

### 5.1 Reading

* At the physical lam both definitions are degenerate: the label is the best
  pose.
* At the soft end the label collapses into the plain mean. Under haddock at
  1/lam = 200 the maximum n_eff is 57,170 against a largest ensemble of 57,200
  poses, i.e. 99.9% of poses weighted almost equally.
* The useful window — where the label is neither the best pose nor the mean, and
  where it varies between complexes in a way that can carry signal — is
  approximately **1/lam = 20 to 50 for binding** and **1/lam = 5 to 20 for
  haddock**.
* The window shifts by a factor of roughly 2.5-4 between the two definitions,
  matching the roughly four-fold reduction in energy magnitude. The two runs are
  therefore consistent with each other as a scale transformation, which is
  evidence that nothing is numerically broken.
* The weighted definition softens but does not remove the dominated cases: at
  1/lam = 10 the minimum n_eff is still 1.003, so at least one complex retains a
  single overwhelming pose. This is recorded, not suppressed.

### 5.2 What these numbers are not

They are not binding affinities and must not be reported as such. lam cannot be
chosen from this data alone; it is fixed by calibration against the MM/GBSA
affinity labels. Until that calibration exists, these are scores in the docking
score's own arbitrary units.

---

## 6. Reproducing

    python /home/zaman/Projects/ppi-data/phase_c/apparent_affinity.py \
      --dock-dir /home/zaman/Projects/ppi-data/phase_c/dock_energies \
      --out /home/zaman/Projects/ppi-data/phase_c/apparent_affinity/apparent_affinity_lambda_scan.csv \
      --energy binding

with --energy haddock and a separate output path for the second definition.
Submit through Slurm, never on the login node. Both runs completed inside a
single short-partition allocation with two CPUs.

Note: summary.csv, the per-complex CSVs and the output files all have Windows
line endings. A bare awk comparison such as $12=="ok" fails on every row
because the value is ok followed by a carriage return. Strip it with
sub(/\r$/,"") before comparing. The script strips whitespace internally.

---

## 7. References

[R1] Zwanzig, R. W. High-Temperature Equation of State by a Perturbation
Method. I. Nonpolar Gases. *Journal of Chemical Physics* **1954**, 22,
1420-1426.

[R2] Blanchard, P.; Higham, D. J.; Higham, N. J. Accurate Computation of the
Log-Sum-Exp and Softmax Functions. MIMS Preprint 2019.16, Manchester Institute
for Mathematical Sciences, 2019; arXiv:1909.03469. *(A later journal version
exists; its volume and page numbers were not verified, so only the preprint is
cited.)*

[R3] Orioli, S.; Larsen, A. H.; Bottaro, S.; Lindorff-Larsen, K. How to Learn
from Inconsistencies: Integrating Molecular Simulations with Experimental Data.
arXiv:1909.06780, 2019. — states the effective-sample-size definition
K = (sum w)^2 / sum w^2 used here as n_eff. *(This quantity is commonly
attributed to Kish's 1965 "Survey Sampling"; that primary source was not
verified directly and is therefore not cited as such.)*

[R4] Vangone, A.; Rodrigues, J. P. G. L. M.; Xue, L. C.; van Zundert, G. C. P.;
Geng, C.; Kurkcuoglu, Z.; Nellen, M.; Narasimhan, S.; Karaca, E.; van Dijk, M.;
Melquiond, A. S. J.; Visscher, K. M.; Trellet, M.; Kastritis, P. L.;
Bonvin, A. M. J. J. Sense and Simplicity in HADDOCK Scoring: Lessons from
CASP-CAPRI Round 1. *Proteins* **2017**, 85 (3), 417-423.
doi:10.1002/prot.25198. — HADDOCK score composition and the 0.2 electrostatics
weight.

[R5] BioExcel / HADDOCK support forum, thread "Why HADDOCK score doesn't have
unit". https://ask.bioexcel.eu/t/why-haddock-score-doesnt-have-unit/215 —
developers state the score is in arbitrary units and must not be read as a
binding affinity.

[R6] Kastritis, P. L.; Bonvin, A. M. J. J. Are Scoring Functions in
Protein-Protein Docking Ready To Predict Interactomes? Clues from a Novel
Binding Affinity Benchmark. *Journal of Proteome Research* **2010**, 9 (5),
2216-2225. doi:10.1021/pr9009854.

[R7] Knegtel, R. M. A.; Kuntz, I. D.; Oshiro, C. M. Molecular Docking to
Ensembles of Protein Structures. *Journal of Molecular Biology* **1997**, 266
(2), 424-440. — precedent for collapsing an ensemble into one energy via a
"Boltzmann-like sum"; they average interaction energies and use no explicit
temperature.

### Not found

No published method was located that applies an exponential or Boltzmann sum to
HADDOCK pose ensembles specifically. The construction here is an adaptation of
[R1] to this data, with [R7] as the closest ensemble-docking precedent. This is
stated as such and not as established practice.

---

## 8. Status and next step

Done: formulation, references, both full runs, verification, outlier diagnosis.

Next: lam cannot be chosen from this data. It is fixed by calibrating S(lam)
against the MM/GBSA affinity labels, over the windows identified in 5.1, and the
choice between the binding and haddock energy definitions is settled by the
same calibration rather than by preference.
