#!/usr/bin/env python
"""
Phase C: how much of the affinity teacher's training data overlaps ours.

The affinity teacher (PPLM-Affinity) was fine-tuned on the public PPB-Affinity collection, which is also
the source of our experimental affinity set, so an honest benchmark has to say how large that overlap is
and what it does to the reported accuracy. This script measures it three ways and invents nothing.

  1. Exact overlap by structure identifier. The teacher's authors publish which PDB entries sit in each of
     their five cross-validation folds. We count how many of our complexes appear in that list, overall
     and separately for our train, validation and test portions. This is the number that decides whether
     our benchmark complexes were seen by the teacher during its training.

  2. Sequence similarity behind the fold split. Scoring a complex only with the fold model that did not
     train on it is clean only if near-identical sequences do not appear in the other folds. For every
     complex of ours that is in fold k, we measure the highest sequence identity between its chains and
     the chains of complexes in the OTHER folds, which is exactly the leak the fold split is meant to
     prevent. A high value means the held-out score is still optimistic.

  3. Similarity between the teacher's training sequences and our synthetic candidate proteins. If the
     candidate proteins are close relatives of the teacher's training proteins, its labels there are
     partly recall rather than prediction, which matters for how much the distilled labels can be trusted.
     Reported as identity bands over all candidate proteins.

One honest limitation, stated here and in the report: we do not have the teacher's training FASTA. We
reconstruct it from our own copy of the same public collection, restricted to the PDB entries its authors
list in the folds. Entries in their folds that are absent from our copy cannot be included, and the script
reports how many those are rather than hiding them.

Needs mmseqs2 on the path (it is in the esmc environment).

Run from /home/zaman/Projects/multimodal-ppi:
  python phase_c/teacher_contamination.py --out_dir /home/zaman/Projects/ppi-data/phase_c/contamination
"""
import os
import csv
import shutil
import argparse
import subprocess
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FOLDS = os.path.join(HERE, "teachers", "pplm", "pplm_code", "data", "affinity", "cv_folds.csv")
BANDS = [(90, 101), (70, 90), (50, 70), (30, 50), (0, 30)]


def fold_of_pdb(path):
    df = pd.read_csv(path)
    m = {}
    for k, col in enumerate(df.columns):
        for v in df[col].dropna():
            v = str(v).strip().upper()
            if v:
                m[v] = k
    return m


def write_fasta(path, records):
    with open(path, "w") as fh:
        for name, seq in records:
            fh.write(f">{name}\n")
            for i in range(0, len(seq), 60):
                fh.write(seq[i:i + 60] + "\n")


def mmseqs_best(query_fa, target_fa, work_dir, threads):
    """Best hit per query. Returns {query: [(target, pident), ...]} for all reported hits."""
    os.makedirs(work_dir, exist_ok=True)
    out = os.path.join(work_dir, "hits.m8")
    tmp = os.path.join(work_dir, "tmp")
    cmd = ["mmseqs", "easy-search", query_fa, target_fa, out, tmp,
           "-s", "7.5", "--max-seqs", "300", "--threads", str(threads),
           "--format-output", "query,target,pident,alnlen,qcovs"]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    hits = {}
    with open(out) as fh:
        for row in csv.reader(fh, delimiter="\t"):
            if len(row) < 5:
                continue
            q, t, pid = row[0], row[1], float(row[2])
            hits.setdefault(q, []).append((t, pid))
    return hits


def band_counts(values):
    out = []
    for lo, hi in BANDS:
        n = int(np.sum((values >= lo) & (values < hi)))
        out.append((lo, hi, n))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="/home/zaman/Projects/ppi-data")
    ap.add_argument("--folds", default=DEFAULT_FOLDS)
    ap.add_argument("--out_dir", default="/home/zaman/Projects/ppi-data/phase_c/contamination")
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--skip_candidates", action="store_true",
                    help="skip part 3, the comparison against the candidate proteins")
    args = ap.parse_args()

    pc = os.path.join(args.data, "phase_c")
    os.makedirs(args.out_dir, exist_ok=True)
    if shutil.which("mmseqs") is None:
        raise SystemExit("mmseqs2 is not on the path; activate the esmc environment first")

    print("=" * 80)
    print("Phase C: overlap between the affinity teacher's training data and ours")
    print("=" * 80)

    folds = fold_of_pdb(os.path.expanduser(args.folds))
    print(f"teacher fold list: {len(folds):,} PDB entries over "
          f"{len(set(folds.values()))} folds")

    exp = pd.read_csv(os.path.join(pc, "experimental_affinity_pairs.csv"))
    exp["complex_pdb"] = exp["complex_pdb"].astype(str).str.strip().str.upper()
    exp["teacher_fold"] = exp["complex_pdb"].map(folds)

    # ---- part 1: exact overlap by structure identifier ----
    print("\n--- 1. exact overlap by structure identifier ---")
    tot, seen = len(exp), int(exp["teacher_fold"].notna().sum())
    print(f"our complexes: {tot:,} rows over {exp['complex_pdb'].nunique():,} distinct PDB entries")
    print(f"in the teacher's training folds: {seen:,} rows ({100.0 * seen / tot:.1f}%), "
          f"{exp.loc[exp['teacher_fold'].notna(), 'complex_pdb'].nunique():,} distinct entries")
    for s in ["train", "val", "test"]:
        sub = exp[exp["split"] == s]
        if len(sub):
            k = int(sub["teacher_fold"].notna().sum())
            print(f"  our {s:>5} split: {len(sub):>6,} rows, {k:>6,} seen by the teacher "
                  f"({100.0 * k / len(sub):.1f}%), {sub['complex_pdb'].nunique():,} distinct entries")
    missing = sorted(set(folds) - set(exp["complex_pdb"]))
    print(f"fold entries we do not hold a sequence for: {len(missing):,} of {len(folds):,} "
          f"(excluded from parts 2 and 3)")

    # ---- build the sequence sets ----
    rec_teacher, rec_ours = [], []
    for i, r in exp.iterrows():
        if pd.isna(r["teacher_fold"]):
            continue
        f = int(r["teacher_fold"])
        for tag, seq in (("R", r["seq_receptor"]), ("L", r["seq_ligand"])):
            rec_teacher.append((f"{r['complex_pdb']}|f{f}|{tag}|{i}", str(seq)))
    for i, r in exp.iterrows():
        for tag, seq in (("R", r["seq_receptor"]), ("L", r["seq_ligand"])):
            rec_ours.append((f"{r['complex_pdb']}|{r['split']}|"
                             f"f{'' if pd.isna(r['teacher_fold']) else int(r['teacher_fold'])}|{tag}|{i}",
                             str(seq)))
    fa_teacher = os.path.join(args.out_dir, "teacher_training_chains.fasta")
    fa_ours = os.path.join(args.out_dir, "our_chains.fasta")
    write_fasta(fa_teacher, rec_teacher)
    write_fasta(fa_ours, rec_ours)
    print(f"\nteacher training chains reconstructed: {len(rec_teacher):,}")

    # ---- part 2: similarity across the fold boundary ----
    print("\n--- 2. sequence identity across the teacher's fold boundary ---")
    hits = mmseqs_best(fa_ours, fa_teacher, os.path.join(args.out_dir, "work_ours"), args.threads)
    rows = []
    for name, _ in rec_ours:
        pdb, split, fold, tag, idx = name.split("|")
        best_other = 0.0
        for t, pid in hits.get(name, []):
            t_pdb, t_fold, t_tag, t_idx = t.split("|")
            if t_pdb == pdb:
                continue                      # the complex itself
            if fold and t_fold == fold:
                continue                      # same fold: not a cross-fold leak
            best_other = max(best_other, pid)
        rows.append({"chain": name, "pdb": pdb, "split": split, "fold": fold,
                     "max_identity_other_folds": best_other})
    cross = pd.DataFrame(rows)
    cross.to_csv(os.path.join(args.out_dir, "cross_fold_identity.csv"), index=False)
    for s in ["train", "val", "test"]:
        sub = cross[cross["split"] == s]
        if len(sub) < 5:
            continue
        v = sub["max_identity_other_folds"].to_numpy()
        print(f"  our {s:>5} chains: n {len(v):>6,}  median {np.median(v):5.1f}%  "
              f"mean {v.mean():5.1f}%  at or above 90%: {int((v >= 90).sum()):,} "
              f"({100.0 * (v >= 90).mean():.1f}%)  at or above 70%: {int((v >= 70).sum()):,} "
              f"({100.0 * (v >= 70).mean():.1f}%)")
    print("  reading: a chain with a near-identical relative in another fold means the held-out score")
    print("  for that complex is still partly optimistic.")

    # ---- part 3: the candidate proteins against the teacher's training chains ----
    if args.skip_candidates:
        print("\n--- 3. skipped by request ---")
        return
    print("\n--- 3. identity between our candidate proteins and the teacher's training chains ---")
    cand_fa = os.path.join(pc, "candidate_proteins.fasta")
    hits_c = mmseqs_best(cand_fa, fa_teacher, os.path.join(args.out_dir, "work_cand"), args.threads)
    n_cand = sum(1 for line in open(cand_fa) if line.startswith(">"))
    best = []
    with open(cand_fa) as fh:
        for line in fh:
            if line.startswith(">"):
                q = line[1:].split()[0]
                best.append(max([p for _, p in hits_c.get(q, [])], default=0.0))
    best = np.asarray(best, dtype=float)
    print(f"candidate proteins: {n_cand:,}")
    for lo, hi, n in band_counts(best):
        label = f"{lo}% to {hi if hi <= 100 else 100}%"
        print(f"  best identity {label:>12}: {n:>7,} ({100.0 * n / max(len(best), 1):5.1f}%)")
    print(f"  no detectable similarity at all: {int((best == 0).sum()):,} "
          f"({100.0 * (best == 0).mean():.1f}%)")
    pd.DataFrame({"best_identity_to_teacher_training": best}).to_csv(
        os.path.join(args.out_dir, "candidate_identity_to_teacher.csv"), index=False)
    print("\nwrote the three tables to:", args.out_dir)


if __name__ == "__main__":
    main()
