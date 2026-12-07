import csv, collections

LIST = "/home/zaman/Projects/ppi-data/docking_sample/docked001_filelist.txt"
AFF  = "/home/zaman/Projects/ppi-data/phase_c/affinity_complexes_chainaware.csv"
OUT  = "/home/zaman/Projects/ppi-data/phase_c/docking_overlap_map.csv"

rows = list(csv.DictReader(open(AFF, newline="")))
aff = collections.defaultdict(list)
for r in rows:
    aff[r["complex_pdb"].strip().lower()].append(r)

out = open(OUT, "w", newline="")
w = csv.writer(out)
w.writerow(["archive", "pdb", "archive_chains", "chain_match", "complex_key",
            "complex_id", "split", "complex_type", "n_chains", "chain_ids",
            "pKd", "mutations"])

tally = collections.Counter()
usable = set()
for line in open(LIST):
    name = line.strip()
    if not name.endswith(".tar.gz"):
        continue
    base = name[:-7]
    pdb, _, chains = base.partition("_")
    pdb = pdb.lower()
    chains = chains.upper()
    if pdb not in aff:
        tally["archive with no measured affinity"] += 1
        continue
    wrote = False
    for r in aff[pdb]:
        have = set(r["chain_ids"].replace(";", "").upper())
        match = "exact" if chains and set(chains) == have else "code_only"
        w.writerow([name, pdb, chains, match, r["complex_key"], r["complex_id"],
                    r["split"], r["complex_type"], r["n_chains"], r["chain_ids"],
                    r["pKd"], r["mutations"]])
        tally["pairing " + match] += 1
        if match == "exact" and r["split"] != "test":
            usable.add(r["complex_key"])
        wrote = True
    if wrote:
        tally["archive matched to at least one complex"] += 1
out.close()

for k in sorted(tally):
    print("%-40s : %d" % (k, tally[k]))
print()
print("complexes with an exact chain match, train or val only :", len(usable))
print("written :", OUT)
