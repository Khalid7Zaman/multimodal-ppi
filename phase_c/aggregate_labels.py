import csv, collections, os, statistics as st

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"
rows = [r for r in csv.DictReader(open(os.path.join(PC, "docking_affinity_join.csv"), newline=""))
        if r["mutations"].strip() in ("", "none", "WT", "wt", "-") and r["pKd"].strip()]

by = collections.defaultdict(list)
for r in rows:
    by[r["complex"]].append(r)

spreads = []
w = csv.writer(open(os.path.join(PC, "docking_affinity_labels.csv"), "w", newline=""))
w.writerow(["complex", "pdb_code", "docking_split", "split_group", "pKd_median",
            "pKd_n", "pKd_spread", "best_match_quality", "affinity_methods", "exp_keys"])
for c, v in sorted(by.items()):
    p = sorted(float(x["pKd"]) for x in v)
    spread = p[-1] - p[0]
    spreads.append(spread)
    order = {"exact": 0, "close": 1, "loose": 2, "weak": 3, "chain_count_differs": 4}
    best = min((x["match_quality"] for x in v), key=lambda q: order.get(q, 9))
    w.writerow([c, v[0]["pdb_code"], v[0]["docking_split"], v[0]["split_group"],
                "%.3f" % st.median(p), len(p), "%.3f" % spread, best,
                ";".join(sorted({x["affinity_method"] for x in v if x["affinity_method"]})),
                ";".join(x["exp_complex_key"] for x in v)])

spreads.sort()
rep = [s for c, v in by.items() for s in [max(float(x["pKd"]) for x in v) - min(float(x["pKd"]) for x in v)] if len(v) > 1]
print("complexes with a wild-type label:", len(by))
print("complexes with more than one measurement:", len(rep))
if rep:
    rep.sort()
    print("disagreement between repeats (pKd units): median %.2f  90th %.2f  max %.2f"
          % (rep[len(rep)//2], rep[int(0.9*len(rep))], rep[-1]))
    print("repeats disagreeing by more than 1.0 pKd:", sum(1 for s in rep if s > 1.0))
    print("repeats disagreeing by more than 2.0 pKd:", sum(1 for s in rep if s > 2.0))
print("written: docking_affinity_labels.csv")
