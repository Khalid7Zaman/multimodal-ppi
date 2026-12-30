import csv, collections, os

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"

m2c = {}
for line in open(os.path.join(PC, "dock_clust_id0.3_cluster.tsv")):
    rep, mem = line.rstrip("\n").split("\t")[:2]
    m2c[mem] = rep

codes = collections.defaultdict(set)
for r in csv.DictReader(open(os.path.join(PC, "docking_complex_proteins.csv"), newline="")):
    for i in r["protein_ids"].split("|"):
        if i:
            codes[m2c.get(i, i)].add(r["pdb_code"])

multi = {k: v for k, v in codes.items() if len(v) > 1}
print("sequence clusters in the collection:", len(codes))
print("clusters spanning more than one PDB code:", len(multi))
print("PDB codes involved:", len(set().union(*multi.values())) if multi else 0)
print("largest cluster spans", max((len(v) for v in codes.values()), default=0), "codes")
