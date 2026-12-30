import csv, collections, os

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"

m2c = {}
for line in open(os.path.join(PC, "dock_clust_id0.3_cluster.tsv")):
    rep, mem = line.rstrip("\n").split("\t")[:2]
    m2c[mem] = rep

first = {}
for r in csv.DictReader(open(os.path.join(PC, "docking_complex_proteins.csv"), newline="")):
    ids = [x for x in r["protein_ids"].split("|") if x]
    first[r["complex"]] = ids[0] if ids else ""

src = csv.DictReader(open(os.path.join(PC, "docking_training_table.csv"), newline=""))
cols = src.fieldnames
out = csv.writer(open(os.path.join(PC, "docking_training_table2.csv"), "w", newline=""))
out.writerow(cols + ["antigen_id", "split_group"])

groups, kept_groups = collections.Counter(), collections.Counter()
for r in src:
    a = first.get(r["complex"], "")
    g = m2c.get(a, a)
    out.writerow([r[c] for c in cols] + [a, g])
    groups[g] += 1
    if r["keep"] == "1":
        kept_groups[g] += 1

print("split groups (all rows):", len(groups))
print("split groups among keep=1:", len(kept_groups))
big = kept_groups.most_common(5)
tot = sum(kept_groups.values())
print("kept complexes:", tot)
for g, n in big:
    print("  largest group %s: %d complexes (%.1f%%)" % (g, n, 100.0 * n / tot))
print("groups with a single complex:", sum(1 for n in kept_groups.values() if n == 1))
