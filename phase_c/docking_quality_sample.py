import csv, collections, tarfile, os, statistics

MAP = "/home/zaman/Projects/ppi-data/phase_c/docking_overlap_map.csv"
SRC = "/data/public/ppi_data/ppi_docked001"
OUT = "/home/zaman/Projects/ppi-data/phase_c/docking_quality_sample.csv"
WANT = 5

by_type = collections.defaultdict(list)
for r in csv.DictReader(open(MAP, newline="")):
    if r["chain_match"] == "exact" and r["split"] in ("train", "val"):
        if r["archive"] not in by_type[r["complex_type"]]:
            by_type[r["complex_type"]].append(r["archive"])

picked = []
for t in sorted(by_type):
    names = sorted(by_type[t])
    step = max(1, len(names) // WANT)
    picked += [(t, n) for n in names[::step][:WANT]]
print("sampling %d archives:" % len(picked))
for t, n in picked:
    print("   %-16s %s" % (t, n))

out = open(OUT, "w", newline="")
w = csv.writer(out)
w.writerow(["archive", "complex_type", "archive_MB", "member", "n_poses",
            "min", "max", "mean", "n_ge_0.23", "n_ge_0.49", "n_ge_0.80"])

for t, name in picked:
    path = os.path.join(SRC, name)
    mb = os.path.getsize(path) / 1048576
    found = {}
    with tarfile.open(path, "r|gz") as tar:
        for m in tar:
            if m.name.endswith(("feature/DockQ.dat", "feature/TMscore.dat")):
                f = tar.extractfile(m)
                if f is not None:
                    found[m.name] = [float(x) for x in f.read().split() if x]
            if len(found) >= 4:
                break
    print("%-18s %6.0f MB  files found: %d" % (name, mb, len(found)))
    for member in sorted(found):
        v = found[member]
        if not v:
            continue
        w.writerow([name, t, "%.0f" % mb, member, len(v),
                    "%.3f" % min(v), "%.3f" % max(v),
                    "%.3f" % statistics.mean(v),
                    sum(1 for x in v if x >= 0.23),
                    sum(1 for x in v if x >= 0.49),
                    sum(1 for x in v if x >= 0.80)])
out.close()
print()
print("written :", OUT)
