import csv, collections

IN = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c/ref_chains.csv"
OUT = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c/complex_partners.csv"

byc = collections.defaultdict(dict)
for r in csv.DictReader(open(IN, newline="")):
    if r["member"] == "ref.com.pdb":
        byc[r["complex"]][int(r["seg_index"])] = r

w = csv.writer(open(OUT, "w", newline=""))
w.writerow(["complex","pdb_code","source","n_mol","name_chains","chains_match",
            "chain_a","len_a","len_b_total","n_mol_b","seq_a","seqs_b"])
n = 0
for c in sorted(byc):
    segs = [byc[c][i] for i in sorted(byc[c])]
    a, b = segs[0], segs[1:]
    w.writerow([c, a["pdb_code"], a["source"], len(segs), a["name_chains"],
                a["chains_match"], a["chain"], a["n_res"],
                sum(int(x["n_res"]) for x in b), len(b),
                a["sequence"], "|".join(x["sequence"] for x in b)])
    n += 1
print("complexes written:", n)
