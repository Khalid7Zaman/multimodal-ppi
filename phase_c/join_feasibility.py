import csv, collections, os, sys

csv.field_size_limit(sys.maxsize)
PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"

def name_chains(name):
    tail = name.split("_", 1)[1] if "_" in name else name[4:]
    return set(tail) if tail.isupper() else set()

dock = [r for r in csv.DictReader(open(os.path.join(PC, "docking_training_table.csv"), newline="")) if r["keep"] == "1"]
by_code = collections.defaultdict(list)
for r in dock:
    by_code[r["pdb_code"].upper()].append(r)

exp = list(csv.DictReader(open(os.path.join(PC, "affinity_complexes_chainaware.csv"), newline="")))

matched = chain_ok = len_ok = no_letters = 0
examples = []
for e in exp:
    code = e["complex_pdb"].upper()
    if code not in by_code:
        continue
    matched += 1
    echains = set(e["chain_ids"].replace(" ", "").split(";"))
    elens = sorted(int(x) for x in e["chain_lengths"].split(";") if x.strip())
    for d in by_code[code]:
        dchains = name_chains(d["complex"])
        if not dchains:
            no_letters += 1
            break
        if echains <= dchains:
            chain_ok += 1
            dlens = sorted([int(d["len_a"])] + [len(s) for s in d["seqs_b"].split("|") if s])
            close = sum(1 for a, b in zip(elens, dlens) if abs(a - b) <= 20)
            if close == len(elens):
                len_ok += 1
            elif len(examples) < 5:
                examples.append((code, e["chain_ids"], elens, d["complex"], dlens))
            break

print("experimental complexes whose code is in the docking set:", matched)
print("  docking complex has no chain letters:", no_letters)
print("  chain ids contained in the docking complex name:", chain_ok)
print("  and all chain lengths agreeing within 20 residues:", len_ok)
print("\nmismatched examples (code, exp chains, exp lengths, dock complex, dock lengths):")
for x in examples:
    print("  ", x)
