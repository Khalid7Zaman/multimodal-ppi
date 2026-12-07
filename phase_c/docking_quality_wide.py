import csv, collections, tarfile, os

MAP   = "/home/zaman/Projects/ppi-data/phase_c/docking_overlap_map.csv"
SRC   = "/data/public/ppi_data/ppi_docked001"
OUT   = "/home/zaman/Projects/ppi-data/phase_c/docking_quality_wide.csv"
NOTES = "/home/zaman/Projects/ppi-data/phase_c/docking_quality_notes.txt"
WANT  = 20
FORCE = ["5d93_DFE.tar.gz"]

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
have = {n for _, n in picked}
for n in FORCE:
    if n not in have and os.path.exists(os.path.join(SRC, n)):
        picked.append(("forced", n))
print("archives to read:", len(picked), flush=True)

out = open(OUT, "w", newline="")
w = csv.writer(out)
w.writerow(["archive", "complex_type", "archive_MB", "n_dockq_files",
            "n_poses", "best_dockq", "n_ge_0.23", "n_ge_0.49", "n_ge_0.80",
            "status"])
notes = open(NOTES, "w")
summary = collections.Counter()

for i, (t, name) in enumerate(picked, 1):
    path = os.path.join(SRC, name)
    mb = os.path.getsize(path) / 1048576
    vals, nfiles, seen = [], 0, []
    try:
        with tarfile.open(path, "r|gz") as tar:
            for m in tar:
                if len(seen) < 20:
                    seen.append(m.name)
                if m.name.endswith("feature/DockQ.dat"):
                    f = tar.extractfile(m)
                    if f is not None:
                        nfiles += 1
                        vals += [float(x) for x in f.read().split() if x]
    except Exception as e:
        notes.write("%s : read error : %s\n" % (name, e))
        w.writerow([name, t, "%.0f" % mb, 0, 0, "", "", "", "", "read_error"])
        summary["read_error"] += 1
        continue
    if not vals:
        notes.write("%s : no feature/DockQ.dat found. first names:\n" % name)
        for s in seen:
            notes.write("    %s\n" % s)
        w.writerow([name, t, "%.0f" % mb, nfiles, 0, "", "", "", "", "no_dockq"])
        summary["no_dockq"] += 1
    else:
        best = max(vals)
        status = ("medium_or_better" if best >= 0.49
                  else "acceptable_only" if best >= 0.23 else "incorrect_only")
        w.writerow([name, t, "%.0f" % mb, nfiles, len(vals), "%.3f" % best,
                    sum(1 for x in vals if x >= 0.23),
                    sum(1 for x in vals if x >= 0.49),
                    sum(1 for x in vals if x >= 0.80), status])
        summary[status] += 1
    print("  %3d/%d  %-18s %6.0f MB  %s" % (i, len(picked), name, mb,
          "no DockQ" if not vals else "best %.3f" % max(vals)), flush=True)

out.close()
notes.close()
print()
for k in sorted(summary):
    print("%-18s : %d" % (k, summary[k]))
print("written :", OUT)
print("notes   :", NOTES)
