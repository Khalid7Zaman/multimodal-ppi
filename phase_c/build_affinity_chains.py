#!/usr/bin/env python
"""
Phase C, block three: rebuild the experimental affinity table chain by chain.

Why this exists. The Phase 1 affinity table glued every chain of one side into a single
sequence, so an antigen bound by an antibody's heavy and light chains appeared as two
"proteins" and the boundary between heavy and light was lost. The group asked for the
number of protein chains actually involved in each measured interaction, and for
antibody-antigen complexes to carry at least three sequences. This script rebuilds the
table from the raw source file, keeping every chain separate, and records how many chains
each measurement covers.

Nothing is overwritten: the Phase 1 CSVs and experimental_affinity_pairs.csv stay as they
are. Two new files are written next to them.

Inputs (read only):
  <data>/affinity/ppb/filtered.csv        raw source, one chain per comma-separated piece
  <data>/affinity/ppb_clean/ppb_{train,val,test}_iface.csv
                                          the leakage-free split, joined on the glued
                                          sequences exactly as Phase 1 built them

Outputs (under <data>/phase_c/):
  affinity_complexes_chainaware.csv   one row per complex, chains kept separate
  affinity_chains_long.csv            one row per chain, for joins and model input

Chain roles. Only assigned where there is evidence:
  - the source file's own Subgroup column (Antibody-Antigen, TCR-pMHC) where present;
  - otherwise a sequence test for the two conserved antibody endings (heavy WGxG,
    light FGxGTK), whose accuracy on the labelled complexes this script prints so the
    figure can be quoted rather than assumed.
Where neither applies the role is 'protein' and the type is 'other'. No role is guessed.

label_source is written for every row and is 'experimental' here, so simulated and
synthetic rows can be appended in the same format later, and a calibration of the
simulated scale can be applied to those rows alone.

Run from ~/Projects/multimodal-ppi:
    python phase_c/build_affinity_chains.py
"""
import os
import re
import argparse
import numpy as np
import pandas as pd

SPLITS = ["train", "val", "test"]

# Conserved C-terminal motifs of the antibody variable domains.
HEAVY_MOTIF = re.compile(r"WG[QKAREP]G[TA]")
LIGHT_MOTIF = re.compile(r"FG[QGSAE]GT[KRQ]")

SEP = ";"  # separator inside a cell, so commas never clash with the CSV itself


def pieces(value):
    """Split a comma-separated field into its pieces, dropping empties."""
    return [p.strip() for p in str(value).split(",") if p.strip()]


def glued(value):
    """Reproduce the Phase 1 concatenation exactly, to join against the clean split."""
    if pd.isna(value):
        return ""
    return "".join(str(value).split(","))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.expanduser("~/Projects/ppi-data"))
    args = ap.parse_args()

    data = os.path.expanduser(args.data)
    raw_path = os.path.join(data, "affinity", "ppb", "filtered.csv")
    clean_dir = os.path.join(data, "affinity", "ppb_clean")
    out_dir = os.path.join(data, "phase_c")
    os.makedirs(out_dir, exist_ok=True)

    print("=" * 72)
    print("Phase C: chain-aware rebuild of the experimental affinity table")
    print("=" * 72)
    print("raw source  :", raw_path)
    print("clean split :", clean_dir)
    print("output      :", out_dir)
    print()

    raw = pd.read_csv(raw_path)
    print(f"raw complexes read: {len(raw):,}")

    # ---- split label, joined on the glued sequences used by Phase 1 ----
    split_of = {}
    for s in SPLITS:
        p = os.path.join(clean_dir, f"ppb_{s}_iface.csv")
        if not os.path.exists(p):
            print("MISSING clean split file:", p)
            continue
        d = pd.read_csv(p, dtype={"pdb": str, "iface_query": str, "iface_text": str})
        for q, t, pdb in zip(d["query"].astype(str), d["text"].astype(str), d["pdb"].astype(str)):
            split_of[(q, t, pdb.upper())] = s

    kd = pd.to_numeric(raw["KD(M)"], errors="coerce")

    rows, long_rows = [], []
    matched = 0
    motif_eval = []

    for i, r in raw.iterrows():
        rec_seqs, lig_seqs = pieces(r["Receptor Sequences"]), pieces(r["Ligand Sequences"])
        rec_ids, lig_ids = pieces(r["Receptor Chains"]), pieces(r["Ligand Chains"])
        if not rec_seqs or not lig_seqs:
            continue
        if len(rec_ids) != len(rec_seqs) or len(lig_ids) != len(lig_seqs):
            # verified to happen in no row of the present file; skipped rather than guessed
            continue
        if not np.isfinite(kd.iloc[i]) or kd.iloc[i] <= 0:
            continue

        pdb = str(r["PDB"]).strip().upper()
        key = (glued(r["Receptor Sequences"]), glued(r["Ligand Sequences"]), pdb)
        split = split_of.get(key, "")
        if split:
            matched += 1

        # ---- complex type: the file's own label first, then the sequence test ----
        subgroup = "" if pd.isna(r.get("Subgroup", np.nan)) else str(r["Subgroup"]).strip()
        heavy_like = [bool(HEAVY_MOTIF.search(s)) for s in rec_seqs + lig_seqs]
        light_like = [bool(LIGHT_MOTIF.search(s)) for s in rec_seqs + lig_seqs]
        motif_antibody = any(heavy_like) and any(light_like)

        if subgroup == "Antibody-Antigen":
            complex_type, type_source = "antibody_antigen", "dataset_label"
        elif subgroup == "TCR-pMHC":
            complex_type, type_source = "tcr_pmhc", "dataset_label"
        elif motif_antibody:
            complex_type, type_source = "antibody_antigen", "sequence_motif"
        else:
            complex_type, type_source = "other", "unassigned"

        if subgroup in ("Antibody-Antigen", "TCR-pMHC"):
            motif_eval.append((subgroup, motif_antibody))

        # ---- per-chain roles ----
        all_seqs = rec_seqs + lig_seqs
        all_ids = rec_ids + lig_ids
        sides = ["receptor"] * len(rec_seqs) + ["ligand"] * len(lig_seqs)

        roles, role_sources = [], []
        if complex_type == "antibody_antigen":
            # the antibody side is the one carrying the variable-domain motifs
            ab_side_hits = {"receptor": 0, "ligand": 0}
            for sd, h, l in zip(sides, heavy_like, light_like):
                ab_side_hits[sd] += int(h or l)
            ab_side = max(ab_side_hits, key=lambda k: ab_side_hits[k]) if any(ab_side_hits.values()) else None
            for sd, h, l in zip(sides, heavy_like, light_like):
                if ab_side is not None and sd != ab_side:
                    roles.append("antigen")
                    role_sources.append("opposite_of_antibody_side")
                elif h and not l:
                    roles.append("heavy")
                    role_sources.append("sequence_motif")
                elif l and not h:
                    roles.append("light")
                    role_sources.append("sequence_motif")
                elif h and l:
                    roles.append("antibody_chain")
                    role_sources.append("sequence_motif_ambiguous")
                else:
                    roles.append("protein")
                    role_sources.append("unassigned")
        else:
            roles = ["protein"] * len(all_seqs)
            role_sources = ["unassigned"] * len(all_seqs)

        pkd = float(-np.log10(kd.iloc[i]))
        complex_key = f"{pdb}|{'+'.join(rec_ids)}|{'+'.join(lig_ids)}|{i}"

        rows.append({
            "complex_key": complex_key,
            "complex_pdb": pdb,
            "complex_id": str(r.get("Complex ID", "")),
            "split": split,
            "n_chains": len(all_seqs),
            "n_receptor_chains": len(rec_seqs),
            "n_ligand_chains": len(lig_seqs),
            "complex_type": complex_type,
            "complex_type_source": type_source,
            "chain_ids": SEP.join(all_ids),
            "chain_sides": SEP.join(sides),
            "chain_roles": SEP.join(roles),
            "chain_lengths": SEP.join(str(len(s)) for s in all_seqs),
            "sequences": SEP.join(all_seqs),
            "pKd": pkd,
            "kd_M": float(kd.iloc[i]),
            "label_source": "experimental",
            "affinity_method": str(r.get("Affinity Method", "")),
            "temperature_K": r.get("Temperature(K)", ""),
            "mutations": "" if pd.isna(r.get("Mutations", np.nan)) else str(r["Mutations"]),
            "source_dataset": str(r.get("Source Data Set", "")),
        })

        for n, (cid, sd, role, rsrc, seq) in enumerate(zip(all_ids, sides, roles, role_sources, all_seqs), 1):
            long_rows.append({
                "complex_key": complex_key,
                "complex_pdb": pdb,
                "split": split,
                "chain_index": n,
                "chain_id": cid,
                "side": sd,
                "chain_role": role,
                "chain_role_source": rsrc,
                "length": len(seq),
                "sequence": seq,
                "n_chains": len(all_seqs),
                "complex_type": complex_type,
                "pKd": pkd,
                "label_source": "experimental",
            })

    wide = pd.DataFrame(rows)
    long = pd.DataFrame(long_rows)

    wide_path = os.path.join(out_dir, "affinity_complexes_chainaware.csv")
    long_path = os.path.join(out_dir, "affinity_chains_long.csv")
    wide.to_csv(wide_path, index=False)
    long.to_csv(long_path, index=False)

    # ---- report ----
    print(f"complexes written : {len(wide):,}")
    print(f"chains written    : {len(long):,}")
    print(f"matched to the leakage-free split: {matched:,} "
          f"({100.0 * matched / max(len(wide), 1):.1f}%); "
          f"no split label: {int((wide['split'] == '').sum()):,}")
    print()

    print("chains per complex:")
    print(wide.groupby(["n_receptor_chains", "n_ligand_chains"]).size().to_string())
    print()
    print("complexes by number of chains:")
    print(wide["n_chains"].value_counts().sort_index().to_string())
    print()
    print("complex type (and where the type came from):")
    print(wide.groupby(["complex_type", "complex_type_source"]).size().to_string())
    print()
    print("chain roles:")
    print(long.groupby(["chain_role", "chain_role_source"]).size().to_string())
    print()

    if motif_eval:
        ev = pd.DataFrame(motif_eval, columns=["subgroup", "motif_says_antibody"])
        print("accuracy of the sequence test against the file's own labels:")
        print(pd.crosstab(ev["subgroup"], ev["motif_says_antibody"]).to_string())
        print()

    ab = wide[wide.complex_type == "antibody_antigen"]
    if len(ab):
        print(f"antibody-antigen complexes: {len(ab):,}; "
              f"of these {int((ab.n_chains >= 3).sum()):,} now carry three or more sequences "
              f"({100.0 * (ab.n_chains >= 3).mean():.1f}%)")
        print()

    print("split sizes in the new table:")
    print(wide.groupby("split").size().to_string())
    print()
    print("Wrote:")
    print("  ", wide_path)
    print("  ", long_path)
    print()
    print("The Phase 1 CSVs and experimental_affinity_pairs.csv were not modified.")


if __name__ == "__main__":
    main()
