import csv, hashlib, os

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"
SEQ_MIN = 20

def sid(s, n=12):
    return hashlib.sha1("".join(s.split()).upper().encode()).hexdigest()[:n]

seqs, per_complex = {}, {}
for r in csv.DictReader(open(os.path.join(PC, "complex_partners.csv"), newline="")):
    parts = [r["seq_a"]] + [x for x in r["seqs_b"].split("|") if x]
    ids = []
    for s in parts:
        if len(s) < SEQ_MIN:
            continue
        i = sid(s); seqs[i] = s; ids.append(i)
    per_complex[r["complex"]] = (r["pdb_code"], ids)

test = set(x.strip() for x in open(os.path.join(PC, "eval_test_ids.txt")) if x.strip())
exact = set(seqs) & test

with open(os.path.join(PC, "docking_proteins.fasta"), "w") as f:
    for i, s in sorted(seqs.items()):
        f.write(">%s\n%s\n" % (i, s))
w = csv.writer(open(os.path.join(PC, "docking_complex_proteins.csv"), "w", newline=""))
w.writerow(["complex", "pdb_code", "protein_ids"])
for c in sorted(per_complex):
    code, ids = per_complex[c]
    w.writerow([c, code, "|".join(ids)])

print("complexes:", len(per_complex))
print("distinct docking sequences:", len(seqs))
print("test proteins:", len(test))
print("EXACT sequence matches to a test protein:", len(exact))
hit = [c for c in per_complex if set(per_complex[c][1]) & exact]
print("complexes touching an exact test sequence:", len(hit))
