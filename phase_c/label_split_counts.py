import csv, collections, os

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"
rows = list(csv.DictReader(open(os.path.join(PC, "docking_affinity_labels.csv"), newline="")))
print("distinct labelled complexes:", len(rows), " distinct names:", len({r["complex"] for r in rows}))
c = collections.Counter(r["docking_split"] for r in rows)
for s in ("train", "val", "test"):
    print("  %-6s %d" % (s, c[s]))
print("  sum:", sum(c.values()))
print("measurements behind them:", sum(int(r["pKd_n"]) for r in rows))
q = collections.Counter(r["best_match_quality"] for r in rows)
print("best match quality:", dict(q))
