import csv, os

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"

dl = {r["complex"]: r for r in csv.DictReader(open(os.path.join(PC, "docking_deleak.csv"), newline=""))}
bad_codes = set(r["pdb_code"] for r in dl.values() if r["leaks"] == "1")
part = {r["complex"]: r for r in csv.DictReader(open(os.path.join(PC, "complex_partners.csv"), newline=""))}

src = csv.DictReader(open(os.path.join(PC, "pose_targets.csv"), newline=""))
cols = src.fieldnames
extra = ["leaks", "leak_code", "keep", "n_mol", "len_a", "len_b_total", "seq_a", "seqs_b"]
out = csv.writer(open(os.path.join(PC, "docking_training_table.csv"), "w", newline=""))
out.writerow(cols + extra)

keep = drop = 0
for r in src:
    c = r["complex"]; d = dl[c]; p = part[c]
    leak_code = 1 if d["pdb_code"] in bad_codes else 0
    k = 0 if leak_code else 1
    out.writerow([r[x] for x in cols] + [d["leaks"], leak_code, k,
                 p["n_mol"], p["len_a"], p["len_b_total"], p["seq_a"], p["seqs_b"]])
    keep += k; drop += (1 - k)

print("rows written:", keep + drop)
print("keep=1:", keep)
print("keep=0 (dropped for leakage):", drop)
