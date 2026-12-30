import csv, collections, os

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"

m2c = {}
for line in open(os.path.join(PC, "dock_clust_id0.3_cluster.tsv")):
    rep, mem = line.rstrip("\n").split("\t")[:2]
    m2c[mem] = rep

role = {}
for r in csv.DictReader(open(os.path.join(PC, "docking_complex_proteins.csv"), newline="")):
    ids = [x for x in r["protein_ids"].split("|") if x]
    for n, i in enumerate(ids):
        role.setdefault(i, set()).add("A" if n == 0 else "B")

size = collections.Counter(m2c.get(i, i) for i in role)
top = size.most_common(5)
print("clusters:", len(size), " total proteins:", len(role))
for rep, n in top:
    mem = [i for i in role if m2c.get(i, i) == rep]
    a = sum(1 for i in mem if role[i] == {"A"})
    b = sum(1 for i in mem if role[i] == {"B"})
    both = sum(1 for i in mem if role[i] == {"A", "B"})
    print("  cluster %s: %d proteins - partner A only %d, partner B only %d, both %d"
          % (rep, n, a, b, both))
aonly = [i for i in role if role[i] == {"A"}]
print("partner-A-only proteins:", len(aonly),
      "in", len(set(m2c.get(i, i) for i in aonly)), "clusters")
