import csv, collections, os

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"
TAB = os.path.join(PC, "docking_training_table.csv")
TARGET = {"train": 0.80, "val": 0.10, "test": 0.10}

rows = list(csv.DictReader(open(TAB, newline="")))
kept = [r for r in rows if r["keep"] == "1"]
size = collections.Counter(r["split_group"] for r in kept)
total = len(kept)
print("kept complexes:", total, " groups:", len(size))

big, big_n = size.most_common(1)[0]
print("largest group %s holds %d (%.1f%%) - placed in train" % (big, big_n, 100.0 * big_n / total))

# Largest-first greedy: each group goes whole to whichever split is furthest
# below its target share. Deterministic, no randomness needed.
assign = {big: "train"}
have = {"train": big_n, "val": 0, "test": 0}
for g, n in sorted(size.items(), key=lambda kv: (-kv[1], kv[0])):
    if g == big:
        continue
    want = max(TARGET, key=lambda s: TARGET[s] - have[s] / total)
    assign[g] = want
    have[want] += n

for s in ("train", "val", "test"):
    print("  %-5s %4d complexes (%.1f%%)  %d groups"
          % (s, have[s], 100.0 * have[s] / total, sum(1 for g in assign if assign[g] == s)))
print("check - total assigned:", sum(have.values()), "of", total)

w = csv.writer(open(os.path.join(PC, "docking_splits.csv"), "w", newline=""))
w.writerow(["complex", "pdb_code", "split_group", "split", "secondary_heldout_family"])
for r in kept:
    g = r["split_group"]
    w.writerow([r["complex"], r["pdb_code"], g, assign[g], 1 if g == big else 0])
print("written:", os.path.join(PC, "docking_splits.csv"))
