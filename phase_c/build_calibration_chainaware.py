#!/usr/bin/env python
"""
Phase C, block three: rebuild the 200-complex MM/GBSA calibration set chain by chain.

The existing calibration set, mmgbsa_calibration_set.csv, carries one welded sequence per
side, so 81 of its 200 complexes understate the chains the measured value covers; 66 are
antibody-antigen, where the heavy and light chains were glued into one sequence. Simulating
from that file would model those complexes as fewer proteins than they are.

This rewrites the same 200 complexes in the chain-aware format, keeping every pair_id
unchanged so that nothing already discussed with the group is invalidated. Each complex is
matched to affinity_complexes_chainaware.csv by its own sequences, not by its PDB code,
because two codes occur twice with different measured values; the match was verified to be
unique for all 200 before this script was written, and the script stops if that ever changes.

The measured values stay where they are, in mmgbsa_calibration_answers.csv, and are NOT
written into the file meant for the collaborator: a timing or accuracy test is only honest
if the answers are not handed over with the set. Nothing is overwritten; the old files stay
untouched and the new ones are written beside them.

Outputs (under <data>/phase_c/):
  mmgbsa_calibration_set_chainaware.csv     one row per complex, chains kept separate
  mmgbsa_calibration_chains_long.csv        one row per chain

Run from ~/Projects/multimodal-ppi on a compute node, not the login node:
    srun --partition=cpu01_96_short --cpus-per-task=2 --mem=8G --time=00:20:00 --pty \
        python phase_c/build_calibration_chainaware.py
"""
import os
import sys
import argparse
import pandas as pd

SEP = ";"

# Columns handed to the collaborator. No affinity value appears here by design.
WIDE_COLUMNS = [
    "pair_id", "complex_pdb", "split", "n_chains", "n_receptor_chains", "n_ligand_chains",
    "complex_type", "complex_type_source", "chain_ids", "chain_sides", "chain_roles",
    "chain_lengths", "total_residues", "sequences", "mutations", "source_dataset",
]


def nows(x):
    return "".join(str(x).split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.expanduser("~/Projects/ppi-data"))
    args = ap.parse_args()

    pc = os.path.join(os.path.expanduser(args.data), "phase_c")
    cal_path = os.path.join(pc, "mmgbsa_calibration_set.csv")
    ca_path = os.path.join(pc, "affinity_complexes_chainaware.csv")

    print("=" * 72)
    print("Phase C: chain-aware rebuild of the MM/GBSA calibration set")
    print("=" * 72)
    print("old calibration set :", cal_path)
    print("chain-aware table   :", ca_path)
    print()

    cal = pd.read_csv(cal_path)
    ca = pd.read_csv(ca_path)
    print(f"calibration complexes read: {len(cal)}")

    # ---- index the chain-aware table by (pdb, welded receptor side, welded ligand side) ----
    seqs = [str(s).split(SEP) for s in ca["sequences"]]
    nrec = ca["n_receptor_chains"].tolist()
    idx = {}
    for i, (s, n, pdb) in enumerate(zip(seqs, nrec, ca["complex_pdb"])):
        idx.setdefault((str(pdb).upper(), "".join(s[:n]), "".join(s[n:])), []).append(i)

    rows, long_rows = [], []
    ambiguous, missing = [], []
    for _, c in cal.iterrows():
        key = (str(c["complex_pdb"]).upper(), nows(c["seq_receptor"]), nows(c["seq_ligand"]))
        found = idx.get(key, [])
        if len(found) != 1:
            (ambiguous if len(found) > 1 else missing).append(str(c["pair_id"]))
            continue
        r = ca.iloc[found[0]]
        lens = [int(x) for x in str(r["chain_lengths"]).split(SEP)]
        rows.append({
            "pair_id": str(c["pair_id"]),
            "complex_pdb": r["complex_pdb"],
            "split": r["split"],
            "n_chains": int(r["n_chains"]),
            "n_receptor_chains": int(r["n_receptor_chains"]),
            "n_ligand_chains": int(r["n_ligand_chains"]),
            "complex_type": r["complex_type"],
            "complex_type_source": r["complex_type_source"],
            "chain_ids": r["chain_ids"],
            "chain_sides": r["chain_sides"],
            "chain_roles": r["chain_roles"],
            "chain_lengths": r["chain_lengths"],
            "total_residues": sum(lens),
            "sequences": r["sequences"],
            "mutations": "" if pd.isna(r.get("mutations", "")) else r.get("mutations", ""),
            "source_dataset": r.get("source_dataset", ""),
        })
        for n, (cid, side, role, seq) in enumerate(
                zip(str(r["chain_ids"]).split(SEP), str(r["chain_sides"]).split(SEP),
                    str(r["chain_roles"]).split(SEP), str(r["sequences"]).split(SEP)), 1):
            long_rows.append({
                "pair_id": str(c["pair_id"]),
                "complex_pdb": r["complex_pdb"],
                "chain_index": n,
                "chain_id": cid,
                "side": side,
                "chain_role": role,
                "length": len(seq),
                "sequence": seq,
                "n_chains": int(r["n_chains"]),
                "complex_type": r["complex_type"],
            })

    if ambiguous or missing:
        print("STOPPING: the match is no longer one-to-one for every complex.")
        print("  ambiguous:", ", ".join(ambiguous) or "none")
        print("  not found:", ", ".join(missing) or "none")
        print("Nothing was written. The identifiers must stay exact, so this needs looking at.")
        sys.exit(1)

    wide = pd.DataFrame(rows)[WIDE_COLUMNS]
    long = pd.DataFrame(long_rows)

    # ---- guards: identifiers preserved, no answers inside, no test rows ----
    assert len(wide) == len(cal), "row count changed"
    assert list(wide["pair_id"]) == [str(x) for x in cal["pair_id"]], "pair_id order or value changed"
    assert not any(c.lower() in ("pkd", "kd_m", "affinity") for c in wide.columns), "an affinity column leaked in"
    n_test = int((wide["split"] == "test").sum())

    wide_path = os.path.join(pc, "mmgbsa_calibration_set_chainaware.csv")
    long_path = os.path.join(pc, "mmgbsa_calibration_chains_long.csv")
    wide.to_csv(wide_path, index=False)
    long.to_csv(long_path, index=False)

    print(f"rebuilt {len(wide)} complexes into {len(long)} chains; "
          f"every pair_id preserved in the same order")
    print()
    print("chains per complex:")
    print(wide["n_chains"].value_counts().sort_index().to_string())
    print()
    print("complex type:")
    print(wide["complex_type"].value_counts().to_string())
    print()
    print("chain roles:")
    print(long["chain_role"].value_counts().to_string())
    print()
    print("split:", wide["split"].value_counts().to_dict(), f"(test rows: {n_test})")
    print(f"complexes whose chain count the old file understated: "
          f"{int((wide['n_chains'] > 2).sum())} of {len(wide)}")
    print(f"total residues per complex: median {int(wide['total_residues'].median())}, "
          f"smallest {int(wide['total_residues'].min())}, largest {int(wide['total_residues'].max())}")
    print()
    print("Wrote:")
    print("  ", wide_path)
    print("  ", long_path)
    print()
    print("The old calibration set and the answers file were not modified, and no measured")
    print("affinity value appears in either new file.")


if __name__ == "__main__":
    main()
