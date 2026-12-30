import csv, os

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"

m2c = {}
for line in open(os.path.join(PC, "dock_clust_id0.3_cluster.tsv")):
    rep, mem = line.rstrip("\n").split("\t")[:2]
    m2c[mem] = rep

test = set(x.strip() for x in open(os.path.join(PC, "eval_test_ids.txt")) if x.strip())
test_clusters = set(m2c.get(t, t) for t in test)
print("test proteins:", len(test), "-> test clusters:", len(test_clusters))

rows = list(csv.DictReader(open(os.path.join(PC, "docking_complex_proteins.csv"), newline="")))
w = csv.writer(open(os.path.join(PC, "docking_deleak.csv"), "w", newline=""))
w.writerow(["complex", "pdb_code", "n_proteins", "n_leaking", "leaks"])

leak_c = clean_c = 0
leak_codes, clean_codes = set(), set()
for r in rows:
    ids = [x for x in r["protein_ids"].split("|") if x]
    nleak = sum(1 for i in ids if m2c.get(i, i) in test_clusters)
    leaks = 1 if nleak else 0
    w.writerow([r["complex"], r["pdb_code"], len(ids), nleak, leaks])
    if leaks:
        leak_c += 1; leak_codes.add(r["pdb_code"])
    else:
        clean_c += 1; clean_codes.add(r["pdb_code"])

print("complexes:", len(rows))
print("LEAKING (share a 30% cluster with a test protein):", leak_c)
print("clean:", clean_c)
print("distinct pdb codes - leaking:", len(leak_codes), "clean:", len(clean_codes),
      "both:", len(leak_codes & clean_codes))
