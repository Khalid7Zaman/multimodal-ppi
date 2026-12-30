import os

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"

test = set(x.strip() for x in open(os.path.join(PC, "eval_test_ids.txt")) if x.strip())

seqs, cur = {}, None
for line in open(os.path.join(PC, "union_deleak.fasta")):
    line = line.strip()
    if not line:
        continue
    if line.startswith(">"):
        cur = line[1:].split()[0]
        if cur in test:
            seqs[cur] = []
        else:
            cur = None
    elif cur:
        seqs[cur].append(line)

print("test sequences recovered:", len(seqs), "of", len(test))
missing = test - set(seqs)
if missing:
    print("MISSING:", len(missing), sorted(missing)[:5])

out = os.path.join(PC, "union_dock_deleak.fasta")
n = 0
with open(out, "w") as f:
    for i, parts in sorted(seqs.items()):
        f.write(">%s\n%s\n" % (i, "".join(parts))); n += 1
    for line in open(os.path.join(PC, "docking_proteins.fasta")):
        f.write(line)
        if line.startswith(">"):
            n += 1
print("written:", out, n, "sequences")
