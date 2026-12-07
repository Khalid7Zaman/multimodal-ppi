import csv, collections

LIST = "/home/zaman/Projects/ppi-data/docking_sample/docked001_filelist.txt"
AFF  = "/home/zaman/Projects/ppi-data/phase_c/affinity_complexes_chainaware.csv"

docked = collections.defaultdict(set)
for line in open(LIST):
    name = line.strip()
    if not name.endswith(".tar.gz"):
        continue
    base = name[:-7]
    pdb, _, chains = base.partition("_")
    docked[pdb.lower()].add(chains.upper())

rows = list(csv.DictReader(open(AFF, newline="")))
aff = collections.defaultdict(list)
for r in rows:
    aff[r["complex_pdb"].strip().lower()].append(r)

shared = set(docked) & set(aff)
rows_covered = [r for p in shared for r in aff[p]]

print("docked archives            :", sum(len(v) for v in docked.values()))
print("distinct docked PDB codes  :", len(docked))
print("our complexes (rows)       :", len(rows))
print("our distinct PDB codes     :", len(aff))
print()
print("docked codes also measured :", len(shared))
print("docked codes NOT measured  :", len(docked) - len(shared))
print("our codes with docking     :", len(shared))
print("our rows with docking      :", len(rows_covered))

by_split = collections.Counter(r["split"] for r in rows_covered)
for k in sorted(by_split):
    print("   split %-5s : %d" % (k, by_split[k]))

by_type = collections.Counter(r["complex_type"] for r in rows_covered)
for k, v in by_type.most_common():
    print("   type  %-16s : %d" % (k, v))

exact = 0
for p in shared:
    want = {frozenset(c) for c in docked[p] if c}
    have = {frozenset(r["chain_ids"].replace(";", "").upper()) for r in aff[p]}
    if want & have:
        exact += 1
print()
print("codes where the chain letters also match exactly :", exact)
