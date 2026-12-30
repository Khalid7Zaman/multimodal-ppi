import csv, collections, os, statistics as st

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"
sp = {r["complex"]: r["split"] for r in csv.DictReader(open(os.path.join(PC, "docking_splits.csv"), newline=""))}
rows = [r for r in csv.DictReader(open(os.path.join(PC, "docking_training_table.csv"), newline=""))
        if r["keep"] == "1"]

for s in ("train", "val", "test"):
    v = [r for r in rows if sp[r["complex"]] == s]
    cnt = collections.Counter(int(r["n_mol"]) for r in v)
    L = sorted(float(r["len_b_total"]) for r in v)
    n = len(L)
    print("%s: %d complexes  n_mol counts %s" % (s, n, dict(sorted(cnt.items()))))
    print("   len_b_total quartiles: %.0f / %.0f / %.0f / %.0f / %.0f"
          % (L[0], L[n//4], L[n//2], L[3*n//4], L[-1]))
    for m in sorted(cnt):
        w = [float(r["len_b_total"]) for r in v if int(r["n_mol"]) == m]
        print("   n_mol=%d: %d complexes, median len_b_total %.0f" % (m, len(w), st.median(w)))
