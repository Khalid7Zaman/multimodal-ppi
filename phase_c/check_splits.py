import csv, collections, os, statistics as st

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"

sp = {r["complex"]: r["split"] for r in csv.DictReader(open(os.path.join(PC, "docking_splits.csv"), newline=""))}
grp = collections.defaultdict(set)
for r in csv.DictReader(open(os.path.join(PC, "docking_splits.csv"), newline="")):
    grp[r["split_group"]].add(r["split"])
bad = {g: s for g, s in grp.items() if len(s) > 1}
print("groups appearing in more than one split:", len(bad))

rows = [r for r in csv.DictReader(open(os.path.join(PC, "docking_training_table.csv"), newline="")) if r["keep"] == "1"]
print("rows:", len(rows), " all have a split:", all(r["complex"] in sp for r in rows))

def num(r, k):
    try:
        return float(r[k])
    except (ValueError, KeyError, TypeError):
        return None

keys = [k for k in ("binding_tail1", "vdw_tail1", "elec_tail1", "poses", "len_a", "len_b_total") if k in rows[0]]
print("\n%-16s %10s %10s %10s" % ("target", "train", "val", "test"))
for k in keys:
    line = []
    for s in ("train", "val", "test"):
        v = [num(r, k) for r in rows if sp[r["complex"]] == s]
        v = [x for x in v if x is not None]
        line.append(st.median(v) if v else float("nan"))
    print("%-16s %10.2f %10.2f %10.2f" % (k, line[0], line[1], line[2]))
