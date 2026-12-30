import csv, collections, os

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"
sp = {r["complex"]: r["split"] for r in csv.DictReader(open(os.path.join(PC, "docking_splits.csv"), newline=""))}
big = {r["complex"] for r in csv.DictReader(open(os.path.join(PC, "docking_splits.csv"), newline="")) if r["secondary_heldout_family"] == "1"}

rows = [r for r in csv.DictReader(open(os.path.join(PC, "docking_training_table.csv"), newline="")) if r["keep"] == "1"]

def report(title, sel):
    print("\n" + title)
    print("%-6s %7s %8s %8s %8s" % ("split", "n", "1 partner", "2", "3+"))
    for s in ("train", "val", "test"):
        v = [r for r in rows if sp[r["complex"]] == s and sel(r)]
        c = collections.Counter(min(int(r["n_mol"]) - 1, 3) for r in v)
        n = len(v) or 1
        print("%-6s %7d %7.1f%% %7.1f%% %7.1f%%"
              % (s, len(v), 100.0*c[1]/n, 100.0*c[2]/n, 100.0*c[3]/n))

report("all kept complexes", lambda r: True)
report("excluding the large antigen family", lambda r: r["complex"] not in big)
c = collections.Counter(min(int(r["n_mol"]) - 1, 3) for r in rows if r["complex"] in big)
print("\nthe large family itself: %d complexes - 1 partner %d, 2 %d, 3+ %d"
      % (len(big), c[1], c[2], c[3]))
