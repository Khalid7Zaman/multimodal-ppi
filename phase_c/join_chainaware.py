import csv, collections, hashlib, os, sys

csv.field_size_limit(sys.maxsize)
PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"

def sid(s, n=12):
    return hashlib.sha1("".join(s.split()).upper().encode()).hexdigest()[:n]

dock = {r["complex"]: r for r in csv.DictReader(open(os.path.join(PC, "docking_training_table.csv"), newline="")) if r["keep"] == "1"}
sp = {r["complex"]: r["split"] for r in csv.DictReader(open(os.path.join(PC, "docking_splits.csv"), newline=""))}

dock_codes = collections.defaultdict(list)
dock_seqs = collections.defaultdict(list)
for c, r in dock.items():
    dock_codes[r["pdb_code"].upper()].append(c)
    for s in [r["seq_a"]] + [x for x in r["seqs_b"].split("|") if x]:
        dock_seqs[sid(s)].append(c)

exp = list(csv.DictReader(open(os.path.join(PC, "affinity_complexes_chainaware.csv"), newline="")))
print("experimental complexes:", len(exp), " docking complexes kept:", len(dock))

code_hit = [e for e in exp if e["complex_pdb"].upper() in dock_codes]
print("sharing a PDB code:", len(code_hit))

seq_hit, risky = [], []
for e in exp:
    ids = {sid(s) for s in e["sequences"].split(";") if s.strip()}
    touch = set()
    for i in ids:
        touch.update(dock_seqs.get(i, []))
    if touch:
        seq_hit.append((e, touch))
        if e["split"] == "test":
            for c in touch:
                if sp.get(c) == "train":
                    risky.append((e["complex_pdb"], c))
print("sharing an exact sequence:", len(seq_hit))
print("experimental split of those:", collections.Counter(e["split"] for e, _ in seq_hit))
print("LEAKAGE - experimental test sequence in our train:", len(risky), risky[:5])
