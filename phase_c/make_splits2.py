import csv, collections, os

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"
TARGET = {"train": 0.80, "val": 0.10, "test": 0.10}

rows = [r for r in csv.DictReader(open(os.path.join(PC, "docking_training_table.csv"), newline=""))
        if r["keep"] == "1"]
total = len(rows)

def bucket(r):
    return "small" if float(r["len_b_total"]) < 300 else "large"

members = collections.defaultdict(list)
for r in rows:
    members[r["split_group"]].append(r)
sizes = {g: len(v) for g, v in members.items()}
big = max(sizes, key=lambda g: sizes[g])

# Each group is placed whole. Within each size bucket, groups are offered
# largest-first to whichever split is furthest below its target share for
# that bucket, so both buckets end up proportionally divided.
bucket_total = collections.Counter(bucket(r) for r in rows)
have = {b: {"train": 0.0, "val": 0.0, "test": 0.0} for b in bucket_total}
assign = {}

def place(g, s):
    assign[g] = s
    for r in members[g]:
        have[bucket(r)][s] += 1

place(big, "train")
for g in sorted(sizes, key=lambda x: (-sizes[x], x)):
    if g in assign:
        continue
    b = collections.Counter(bucket(r) for r in members[g]).most_common(1)[0][0]
    want = max(TARGET, key=lambda s: TARGET[s] - have[b][s] / bucket_total[b])
    place(g, want)

print("bucket totals:", dict(bucket_total))
for b in sorted(bucket_total):
    h = have[b]
    print("  %-6s " % b + "  ".join("%s %.1f%%" % (s, 100.0 * h[s] / bucket_total[b])
                                    for s in ("train", "val", "test")))
cnt = collections.Counter(assign[r["split_group"]] for r in rows)
for s in ("train", "val", "test"):
    print("  %-5s %4d complexes (%.1f%%)" % (s, cnt[s], 100.0 * cnt[s] / total))

w = csv.writer(open(os.path.join(PC, "docking_splits.csv"), "w", newline=""))
w.writerow(["complex", "pdb_code", "split_group", "split", "secondary_heldout_family"])
for r in rows:
    g = r["split_group"]
    w.writerow([r["complex"], r["pdb_code"], g, assign[g], 1 if g == big else 0])
print("written: docking_splits.csv")
