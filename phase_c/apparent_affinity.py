#!/usr/bin/env python3
"""Exponential-sum (Boltzmann-type) apparent affinity from docking pose ensembles.

Phase C, TriWeave.

For each complex with pose energies E_i (i = 1..N), taken from the `binding`
column of the per-complex docking-energy CSVs, this computes

    S(lam) = -(1/lam) * ln[ (1/N) * sum_i exp(-lam * E_i) ]

together with diagnostics showing how much of the ensemble actually contributes
at each value of lam. The algebraic form is the Zwanzig exponential-average
identity [1].

Energy scale
------------
The pose energies in this dataset are HADDOCK-style force-field and empirical
terms. The HADDOCK score is a weighted sum of such terms [4]; its authors state
that it is in arbitrary units and must not be read as a binding affinity, and
measured correlation between docking scores and experimental affinity lies
between -0.32 and 0.18 across scoring functions tested [5]. The inverse scale
lam is therefore NOT fixed to 1/(k_B T). It is scanned, and the value
corresponding to T = 298.15 K (1/0.59248 per kcal/mol) is included only as a
labelled reference point. Output columns are scores, not kcal/mol, until
calibration against independent affinity labels has been done.

Numerics
--------
The sum is evaluated with the most favourable pose factored out, so every
exponential argument is <= 0 and overflow is impossible; underflow of
negligible terms to zero is harmless [2].

References
----------
[1] Zwanzig, R. W. High-Temperature Equation of State by a Perturbation Method.
    I. Nonpolar Gases. J. Chem. Phys. 1954, 22, 1420-1426.
[2] Blanchard, P.; Higham, D. J.; Higham, N. J. Accurate Computation of the
    Log-Sum-Exp and Softmax Functions. MIMS Preprint 2019.16, Manchester
    Institute for Mathematical Sciences, 2019; arXiv:1909.03469.
[3] Orioli, S.; Larsen, A. H.; Bottaro, S.; Lindorff-Larsen, K. How to Learn
    from Inconsistencies: Integrating Molecular Simulations with Experimental
    Data. arXiv:1909.06780, 2019. (effective sample size used here as n_eff)
[4] Vangone, A.; Rodrigues, J. P. G. L. M.; Xue, L. C.; van Zundert, G. C. P.;
    Geng, C.; Kurkcuoglu, Z.; Nellen, M.; Narasimhan, S.; Karaca, E.;
    van Dijk, M.; Melquiond, A. S. J.; Visscher, K. M.; Trellet, M.;
    Kastritis, P. L.; Bonvin, A. M. J. J. Sense and Simplicity in HADDOCK
    Scoring: Lessons from CASP-CAPRI Round 1. Proteins 2017, 85 (3), 417-423.
[5] Kastritis, P. L.; Bonvin, A. M. J. J. Are Scoring Functions in
    Protein-Protein Docking Ready To Predict Interactomes? Clues from a Novel
    Binding Affinity Benchmark. J. Proteome Res. 2010, 9 (5), 2216-2225.
[6] Knegtel, R. M. A.; Kuntz, I. D.; Oshiro, C. M. Molecular Docking to
    Ensembles of Protein Structures. J. Mol. Biol. 1997, 266 (2), 424-440.

No published method was found that applies an exponential sum to HADDOCK pose
ensembles specifically; this is an adaptation of [1], with [6] as the closest
ensemble-docking precedent.

Author: Khalid Zaman, Research Assistant Professor (RAP).
Supervisor: Prof. Zhaoxi Sun, SUAT.
"""

import argparse
import csv
import math
import os
import sys
import time

import numpy as np

# R = 0.0019872 kcal/(mol K); T = 298.15 K
KT_298 = 0.0019872 * 298.15

# Inverse scales to scan, as 1/(energy units). The first is the physical value
# at 298.15 K, kept as a reference point only; the rest span the range where
# poses tens of units above the best begin to contribute.
DEFAULT_LAMBDAS = [1.0 / KT_298, 1.0 / 5.0, 1.0 / 10.0, 1.0 / 20.0,
                   1.0 / 50.0, 1.0 / 100.0, 1.0 / 200.0]

OUT_COLUMNS = ["complex", "energy_def", "n_poses", "n_nonfinite", "e_min",
               "e_max", "e_mean", "lambda", "kt_equiv", "s_norm", "s_unnorm",
               "gap", "w_top", "n_eff", "n_eff_frac"]


def read_complex_list(summary_path):
    """Complex names with status ok, from summary.csv.

    Values are stripped, so a trailing carriage return from Windows-style line
    endings does not break the status comparison.
    """
    names = []
    skipped = 0
    with open(summary_path, newline="") as fh:
        for row in csv.DictReader(fh):
            name = (row.get("complex") or "").strip()
            status = (row.get("status") or "").strip()
            if not name:
                continue
            if status == "ok":
                names.append(name)
            else:
                skipped += 1
    return names, skipped


# Pose energy definitions.
#   binding  - the raw `binding` column, in which electrostatics is unscaled.
#   haddock  - the published CAPRI-stage HADDOCK score, 1.0*vdw + 0.2*elec
#              + 1.0*desolvation [4]. The 0.2 weight on electrostatics is the
#              authors' own remedy for the unscreened Coulomb term dominating
#              the raw sum; it is cited, not invented here.
ENERGY_DEFS = {
    "binding": {"binding": 1.0},
    "haddock": {"vdw": 1.0, "elec": 0.2, "desolvation": 1.0},
}


def read_energy(path, energy_def):
    """The chosen pose energy for one per-complex CSV, as float64."""
    weights = ENERGY_DEFS[energy_def]
    columns = list(weights)
    try:
        import pandas as pd
        frame = pd.read_csv(path, usecols=columns)
        total = np.zeros(len(frame), dtype=np.float64)
        for column, weight in weights.items():
            total += weight * frame[column].to_numpy(dtype=np.float64)
        return total
    except ImportError:
        pass
    values = []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            total = 0.0
            for column, weight in weights.items():
                raw = (row.get(column) or "").strip()
                if raw == "":
                    total = math.nan
                    break
                try:
                    total += weight * float(raw)
                except ValueError:
                    total = math.nan
                    break
            values.append(total)
    return np.asarray(values, dtype=np.float64)


def ensemble_stats(energies, lambdas):
    """S(lam) and diagnostics for one pose ensemble."""
    finite = np.isfinite(energies)
    n_nonfinite = int(energies.size - finite.sum())
    e = energies[finite]
    n = int(e.size)
    if n == 0:
        return n, n_nonfinite, None, None, None, []

    e_min = float(e.min())
    e_max = float(e.max())
    e_mean = float(e.mean())

    rows = []
    for lam in lambdas:
        # Factor out the most favourable pose: all arguments are <= 0.
        w = np.exp(-lam * (e - e_min))
        sum_w = float(w.sum())
        sum_w2 = float(np.dot(w, w))

        s_unnorm = e_min - math.log(sum_w) / lam
        s_norm = s_unnorm + math.log(n) / lam
        w_top = 1.0 / sum_w                 # weight of the best-scoring pose
        n_eff = (sum_w * sum_w) / sum_w2    # effective number of poses

        rows.append({
            "lambda": lam,
            "kt_equiv": 1.0 / lam,
            "s_norm": s_norm,
            "s_unnorm": s_unnorm,
            "gap": s_norm - e_min,
            "w_top": w_top,
            "n_eff": n_eff,
            "n_eff_frac": n_eff / n,
        })
    return n, n_nonfinite, e_min, e_max, e_mean, rows


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Exponential-sum apparent affinity over docking pose ensembles.")
    parser.add_argument("--dock-dir", required=True,
                        help="folder holding the per-complex CSVs and summary.csv")
    parser.add_argument("--out", required=True, help="output CSV path")
    parser.add_argument("--only", default="",
                        help="comma-separated complex names; default is all ok rows")
    parser.add_argument("--limit", type=int, default=0,
                        help="process at most this many complexes (0 = no limit)")
    parser.add_argument("--lambdas", default="",
                        help="comma-separated lambda values; default is the built-in scan")
    parser.add_argument("--energy", default="binding", choices=sorted(ENERGY_DEFS),
                        help="pose energy definition (default: binding)")
    args = parser.parse_args(argv)

    dock_dir = os.path.abspath(args.dock_dir)
    out_path = os.path.abspath(args.out)
    summary_path = os.path.join(dock_dir, "summary.csv")

    if args.lambdas.strip():
        lambdas = [float(v) for v in args.lambdas.split(",") if v.strip()]
    else:
        lambdas = list(DEFAULT_LAMBDAS)
    if any(lam <= 0 for lam in lambdas):
        parser.error("every lambda must be greater than zero")

    if args.only.strip():
        names = [v.strip() for v in args.only.split(",") if v.strip()]
        skipped = 0
    else:
        if not os.path.isfile(summary_path):
            parser.error("summary.csv not found in %s" % dock_dir)
        names, skipped = read_complex_list(summary_path)
    if args.limit > 0:
        names = names[:args.limit]

    print("dock dir   : %s" % dock_dir)
    print("output     : %s" % out_path)
    print("complexes  : %d (skipped, status not ok: %d)" % (len(names), skipped))
    print("energy     : %s = %s" % (args.energy, " + ".join(
        "%g*%s" % (w, c) for c, w in ENERGY_DEFS[args.energy].items())))
    print("lambda scan: %s" % ", ".join("%.6g" % lam for lam in lambdas))
    print("note       : scores are in the docking score's own arbitrary units, "
          "not kcal/mol", flush=True)

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)

    failures = 0
    processed = 0
    total_poses = 0
    started = time.time()

    with open(out_path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=OUT_COLUMNS)
        writer.writeheader()

        for index, name in enumerate(names, start=1):
            csv_path = os.path.join(dock_dir, "dock_energies_" + name + ".csv")
            if not os.path.exists(csv_path):
                csv_path = os.path.join(dock_dir, name + ".csv")
            t0 = time.time()
            if not os.path.isfile(csv_path):
                print("[%d/%d] %s MISSING FILE %s" % (index, len(names), name, csv_path),
                      flush=True)
                failures += 1
                continue
            try:
                energies = read_energy(csv_path, args.energy)
            except Exception as exc:
                print("[%d/%d] %s READ FAILED: %s" % (index, len(names), name, exc),
                      flush=True)
                failures += 1
                continue

            n, n_nonfinite, e_min, e_max, e_mean, rows = ensemble_stats(energies, lambdas)
            if n == 0:
                print("[%d/%d] %s NO USABLE POSES" % (index, len(names), name), flush=True)
                failures += 1
                continue

            for row in rows:
                record = {"complex": name, "energy_def": args.energy,
                          "n_poses": n, "n_nonfinite": n_nonfinite,
                          "e_min": "%.6f" % e_min, "e_max": "%.6f" % e_max,
                          "e_mean": "%.6f" % e_mean,
                          "lambda": "%.8g" % row["lambda"],
                          "kt_equiv": "%.8g" % row["kt_equiv"],
                          "s_norm": "%.6f" % row["s_norm"],
                          "s_unnorm": "%.6f" % row["s_unnorm"],
                          "gap": "%.6f" % row["gap"],
                          "w_top": "%.6g" % row["w_top"],
                          "n_eff": "%.6g" % row["n_eff"],
                          "n_eff_frac": "%.6g" % row["n_eff_frac"]}
                writer.writerow(record)
            fh.flush()

            processed += 1
            total_poses += n
            print("[%d/%d] %s poses=%d e_min=%.3f n_eff(physical)=%.3g "
                  "n_eff(lam=1/50)=%.4g %.1fs"
                  % (index, len(names), name, n, e_min,
                     rows[0]["n_eff"],
                     next((r["n_eff"] for r in rows if abs(r["kt_equiv"] - 50.0) < 1e-9),
                          float("nan")),
                     time.time() - t0), flush=True)

    print("---")
    print("processed  : %d" % processed)
    print("failures   : %d" % failures)
    print("total poses: %d" % total_poses)
    print("elapsed    : %.1f s" % (time.time() - started))
    print("written    : %s" % out_path)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
