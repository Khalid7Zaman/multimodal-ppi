import csv, collections, os, sys

csv.field_size_limit(sys.maxsize)
PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"

def name_chains(name):
    tail = name.split("_", 1)[1] if "_" in name else name[4:]
    return set(tail) if tail.isupper() else set()

dock = [r for r in csv.DictReader(open(os.path.join(PC, "docking_training_table.csv"), newline="")) if r["keep"] == "1"]
sp = {r["complex"]: r["split"] for r in csv.DictReader(open(os.path.join(PC, "docking_splits.csv"), newline=""))}
by_code = collections.defaultdict(list)
for r in dock:
    by_code[r["pdb_code"].upper()].append(r)

exp = list(csv.DictReader(open(os.path.join(PC, "affinity_complexes_chainaware.csv"), newline="")))

fh = open(os.path.join(PC, "docking_affinity_join.csv"), "w", newline="")
w = csv.writer(fh)
w.writerow(["complex", "pdb_code", "docking_split", "split_group",
            "exp_complex_key", "exp_split", "pKd", "kd_M", "label_source",
            "affinity_method", "temperature_K", "mutations",
            "exp_chain_lengths", "dock_chain_lengths", "max_length_diff", "match_quality"])

n = collections.Counter()
for e in exp:
    code = e["complex_pdb"].upper()
    if code not in by_code:
        continue
    echains = set(e["chain_ids"].replace(" ", "").split(";"))
    elens = sorted(int(x) for x in e["chain_lengths"].split(";") if x.strip())
    for d in by_code[code]:
        if not name_chains(d["complex"]) or not echains <= name_chains(d["complex"]):
            continue
        dlens = sorted([int(d["len_a"])] + [len(s) for s in d["seqs_b"].split("|") if s])
        diff = max((abs(a - b) for a, b in zip(elens, dlens)), default=-1) if len(elens) == len(dlens) else -1
        q = "exact" if diff == 0 else "close" if 0 < diff <= 20 else "loose" if 0 < diff <= 80 else "weak" if diff > 80 else "chain_count_differs"
        n[q] += 1
        w.writerow([d["complex"], d["pdb_code"], sp.get(d["complex"], ""), d["split_group"],
                    e["complex_key"], e["split"], e["pKd"], e["kd_M"], e["label_source"],
                    e["affinity_method"], e["temperature_K"], e["mutations"],
                    ";".join(map(str, elens)), ";".join(map(str, dlens)), diff, q])
        break

print("rows written:", sum(n.values()))
for k in ("exact", "close", "loose", "weak", "chain_count_differs"):
    print("  %-20s %d" % (k, n[k]))
fh.close()
rows = list(csv.DictReader(open(os.path.join(PC, "docking_affinity_join.csv"), newline="")))
print("distinct docking complexes with a label:", len({r["complex"] for r in rows}))
print("distinct experimental complexes matched:", len({r["exp_complex_key"] for r in rows}))
