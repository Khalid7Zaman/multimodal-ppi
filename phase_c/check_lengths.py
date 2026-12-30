import csv, os, statistics as st

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"
sp = {r["complex"]: (r["split"], r["secondary_heldout_family"])
      for r in csv.DictReader(open(os.path.join(PC, "docking_splits.csv"), newline=""))}
rows = [r for r in csv.DictReader(open(os.path.join(PC, "docking_training_table.csv"), newline=""))
        if r["keep"] == "1"]

def med(sel, k):
    v = [float(r[k]) for r in rows if sel(r)]
    return st.median(v) if v else float("nan")

subsets = (("all", lambda r: True),
           ("excluding large family", lambda r: sp[r["complex"]][1] == "0"),
           ("1-partner only", lambda r: int(r["n_mol"]) == 2),
           ("2-partner only", lambda r: int(r["n_mol"]) == 3))

print("partner-B total length")
print("%-28s %8s %8s %8s" % ("subset", "train", "val", "test"))
for name, sel in subsets:
    vals = [med(lambda r, s=s, f=sel: sp[r["complex"]][0] == s and f(r), "len_b_total")
            for s in ("train", "val", "test")]
    print("%-28s %8.0f %8.0f %8.0f" % (name, *vals))

print("\nantigen length (len_a)")
print("%-28s %8s %8s %8s" % ("subset", "train", "val", "test"))
for name, sel in subsets:
    vals = [med(lambda r, s=s, f=sel: sp[r["complex"]][0] == s and f(r), "len_a")
            for s in ("train", "val", "test")]
    print("%-28s %8.0f %8.0f %8.0f" % (name, *vals))
