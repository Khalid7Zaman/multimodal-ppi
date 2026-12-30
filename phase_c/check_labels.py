import csv, collections, os

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"
rows = list(csv.DictReader(open(os.path.join(PC, "docking_affinity_join.csv"), newline="")))

def is_wt(r):
    return r["mutations"].strip() in ("", "none", "WT", "wt", "-")

wt = [r for r in rows if is_wt(r)]
print("rows:", len(rows))
print("wild-type rows:", len(wt), "  mutant rows:", len(rows) - len(wt))
print("docking complexes with at least one wild-type label:", len({r["complex"] for r in wt}))
print("docking complexes with any label:", len({r["complex"] for r in rows}))

print("\nby match quality:")
q = collections.Counter((r["match_quality"], "wt" if is_wt(r) else "mut") for r in rows)
for k in sorted(q):
    print("  %-22s %s" % ("/".join(k), q[k]))

print("\nwild-type labels by docking split:")
s = collections.Counter(r["docking_split"] for r in wt)
for k in sorted(s):
    print("  %-6s %d" % (k, s[k]))

pk = [float(r["pKd"]) for r in wt if r["pKd"].strip()]
if pk:
    pk.sort()
    print("\npKd of wild-type labels: n %d  min %.2f  median %.2f  max %.2f"
          % (len(pk), pk[0], pk[len(pk)//2], pk[-1]))
print("label sources:", dict(collections.Counter(r["label_source"] for r in wt)))
