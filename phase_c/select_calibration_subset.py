#!/usr/bin/env python
"""
Phase C, block three: select the N least similar complexes from the chain-aware
MM/GBSA calibration set, for the simulation timing test.

The collaborator asked for a sample of complexes with the lowest possible pairwise
sequence similarity, to measure what one MM/GBSA calculation costs. This picks them
from mmgbsa_calibration_set_chainaware.csv, so the chains are already correct and the
pair_ids already known to the group.

How "least similar" is decided, and it is measured, not assumed:
  1. Every chain of the 200 complexes is written to a FASTA file.
  2. mmseqs2 clusters those chains at a sequence-identity threshold (default 0.3,
     the threshold used for this project's leakage audits).
  3. Two complexes are treated as related if they share a chain cluster. The
     selection then takes complexes no two of which share any cluster, so each
     selected complex sits in its own neighbourhood of sequence space.
  4. The quota is spread across the chain-count shapes present in the set (2, 3, 4
     and 6 chains) in proportion to how common each shape is, with at least one of
     each, so the test does not consist only of easy two-chain cases.
  5. Within a shape, smaller complexes are preferred, since a timing test should be
     runnable; --max-residues drops complexes above a size, and the script reports
     how many were dropped for that reason rather than hiding them.

No affinity value is read or written here. The measured values stay in
mmgbsa_calibration_answers.csv and are matched by pair_id only after the collaborator
returns his numbers.

Outputs (under <data>/phase_c/):
  mmgbsa_timing_subset.csv              the selected complexes, chain-aware
  mmgbsa_timing_subset_chains.csv       one row per chain of the selected complexes

Run from ~/Projects/multimodal-ppi on a compute node, not the login node:
    srun --partition=cpu01_96_short --cpus-per-task=4 --mem=8G --time=00:30:00 --pty \
        python phase_c/select_calibration_subset.py
"""
import os
import shutil
import argparse
import subprocess
import tempfile
import pandas as pd

SEP = ";"


def cluster_chains(chain_seqs, identity, threads, workdir):
    """Cluster the chains with mmseqs2; return {chain_key: cluster_representative}."""
    fasta = os.path.join(workdir, "chains.fasta")
    with open(fasta, "w") as f:
        for key, seq in chain_seqs.items():
            f.write(f">{key}\n{seq}\n")
    out = os.path.join(workdir, "clust")
    tmp = os.path.join(workdir, "tmp")
    cmd = ["mmseqs", "easy-cluster", fasta, out, tmp,
           "--min-seq-id", str(identity), "-c", "0.5", "--cov-mode", "1",
           "--threads", str(threads), "-v", "1"]
    print("running:", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)
    table = out + "_cluster.tsv"
    rep_of = {}
    with open(table) as f:
        for line in f:
            rep, member = line.rstrip("\n").split("\t")[:2]
            rep_of[member] = rep
    return rep_of


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.expanduser("~/Projects/ppi-data"))
    ap.add_argument("--n", type=int, default=50, help="how many complexes to select")
    ap.add_argument("--identity", type=float, default=0.3,
                    help="mmseqs2 identity threshold for calling two chains related")
    ap.add_argument("--max-residues", type=int, default=1200,
                    help="skip complexes larger than this many residues in total")
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()

    pc = os.path.join(os.path.expanduser(args.data), "phase_c")
    src = os.path.join(pc, "mmgbsa_calibration_set_chainaware.csv")

    print("=" * 72)
    print(f"Phase C: selecting {args.n} least-similar complexes for the timing test")
    print("=" * 72)
    print("source:", src)
    print()

    df = pd.read_csv(src)
    print(f"calibration complexes available: {len(df)}")

    df["total_residues"] = df["total_residues"].astype(int)
    too_big = df[df["total_residues"] > args.max_residues]
    pool = df[df["total_residues"] <= args.max_residues].copy()
    print(f"excluded for size (> {args.max_residues} residues): {len(too_big)}; "
          f"pool: {len(pool)}")

    # ---- cluster every chain of the pool ----
    chain_seqs = {}
    for _, r in pool.iterrows():
        for n, seq in enumerate(str(r["sequences"]).split(SEP), 1):
            chain_seqs[f"{r['pair_id']}_c{n}"] = seq

    if shutil.which("mmseqs") is None:
        print("mmseqs2 was not found on the path. Activate the esmc environment first;")
        print("nothing was written.")
        return

    workdir = tempfile.mkdtemp(prefix="calsel_")
    try:
        rep_of = cluster_chains(chain_seqs, args.identity, args.threads, workdir)
    finally:
        pass  # the temporary directory is left for inspection and cleaned by the system

    pool["clusters"] = [
        frozenset(rep_of.get(f"{r['pair_id']}_c{n}", f"{r['pair_id']}_c{n}")
                  for n in range(1, int(r["n_chains"]) + 1))
        for _, r in pool.iterrows()
    ]
    print(f"chains clustered: {len(chain_seqs)}; distinct clusters: "
          f"{len(set(rep_of.values()))}")
    print()

    # ---- quota per chain-count shape, at least one of each ----
    shapes = sorted(pool["n_chains"].unique())
    counts = {s: int((pool["n_chains"] == s).sum()) for s in shapes}
    total = sum(counts.values())
    quota = {s: max(1, round(args.n * counts[s] / total)) for s in shapes}
    # trim or pad the quotas so they sum to n
    while sum(quota.values()) > args.n:
        s = max(quota, key=lambda k: (quota[k], k))
        if quota[s] > 1:
            quota[s] -= 1
        else:
            break
    while sum(quota.values()) < args.n:
        s = max(shapes, key=lambda k: counts[k] - quota[k])
        quota[s] += 1

    print("quota by number of chains (shape: available -> selected target):")
    for s in shapes:
        print(f"  {s} chains: {counts[s]} -> {quota[s]}")
    print()

    # ---- greedy selection: no two selected complexes share a chain cluster ----
    selected, used_clusters = [], set()
    for s in shapes:
        cand = pool[pool["n_chains"] == s].sort_values(["total_residues", "pair_id"])
        taken = 0
        for _, r in cand.iterrows():
            if taken >= quota[s]:
                break
            if r["clusters"] & used_clusters:
                continue
            selected.append(r)
            used_clusters |= r["clusters"]
            taken += 1
        if taken < quota[s]:
            print(f"note: only {taken} of the {quota[s]} wanted complexes with {s} chains "
                  f"are unrelated to those already chosen")

    # ---- if short of n, fill with any remaining unrelated complex ----
    if len(selected) < args.n:
        chosen_ids = {r["pair_id"] for r in selected}
        for _, r in pool.sort_values(["total_residues", "pair_id"]).iterrows():
            if len(selected) >= args.n:
                break
            if r["pair_id"] in chosen_ids or (r["clusters"] & used_clusters):
                continue
            selected.append(r)
            used_clusters |= r["clusters"]
            chosen_ids.add(r["pair_id"])

    out = pd.DataFrame(selected).drop(columns=["clusters"])
    out_path = os.path.join(pc, "mmgbsa_timing_subset.csv")
    out.to_csv(out_path, index=False)

    long_rows = []
    for _, r in out.iterrows():
        ids = str(r["chain_ids"]).split(SEP)
        sides = str(r["chain_sides"]).split(SEP)
        roles = str(r["chain_roles"]).split(SEP)
        seqs = str(r["sequences"]).split(SEP)
        for n, (cid, side, role, seq) in enumerate(zip(ids, sides, roles, seqs), 1):
            long_rows.append({"pair_id": r["pair_id"], "complex_pdb": r["complex_pdb"],
                              "chain_index": n, "chain_id": cid, "side": side,
                              "chain_role": role, "length": len(seq), "sequence": seq,
                              "n_chains": r["n_chains"], "complex_type": r["complex_type"]})
    long = pd.DataFrame(long_rows)
    long_path = os.path.join(pc, "mmgbsa_timing_subset_chains.csv")
    long.to_csv(long_path, index=False)

    # ---- report ----
    print(f"selected {len(out)} complexes, {len(long)} chains, "
          f"no two sharing a chain cluster at {args.identity:.0%} identity")
    print()
    print("chains per complex:")
    print(out["n_chains"].value_counts().sort_index().to_string())
    print()
    print("complex type:")
    print(out["complex_type"].value_counts().to_string())
    print()
    print("chain roles:")
    print(long["chain_role"].value_counts().to_string())
    print()
    print("split:", out["split"].value_counts().to_dict())
    print(f"total residues per complex: median {int(out['total_residues'].median())}, "
          f"smallest {int(out['total_residues'].min())}, largest {int(out['total_residues'].max())}; "
          f"sum over the selection {int(out['total_residues'].sum())}")
    print()
    print("Wrote:")
    print("  ", out_path)
    print("  ", long_path)
    print()
    print("No affinity value is in either file; the measured values stay in")
    print("mmgbsa_calibration_answers.csv and are joined by pair_id afterwards.")


if __name__ == "__main__":
    main()
