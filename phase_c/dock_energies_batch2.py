import tarfile, csv, collections, os, multiprocessing

MAP  = "/home/zaman/Projects/ppi-data/phase_c/docking_overlap_map.csv"
SRC  = "/data/public/ppi_data/ppi_docked001"
DEST = "/home/zaman/Projects/ppi-data/phase_c/dock_energies"
SUMM = "/home/zaman/Projects/ppi-data/phase_c/dock_energy_summary2.csv"
WANT = 40
WORKERS = 16

FIELDS = ["pose_index", "filename", "run", "total", "vdw", "elec", "air",
          "desolvation", "internal_free", "internal_complex", "binding",
          "buried_surface"]

def num(t):
    try:
        return float(t.strip().rstrip(","))
    except ValueError:
        return ""

def one(job):
    archive, ctype, key, pkd = job
    path = os.path.join(SRC, archive)
    out_path = os.path.join(DEST, archive.replace(".tar.gz", "") + ".csv")
    rows, rec, run, binding = [], {}, "", []
    atom_lines = 0
    if os.path.exists(out_path):
        n = sum(1 for _ in open(out_path)) - 1
        if n > 0:
            return (archive, ctype, key, pkd, n, "", "", "already_done")
    try:
        with tarfile.open(path, "r|gz") as tar:
            found = False
            for m in tar:
                if not m.name.endswith("dock.pdb"):
                    continue
                found = True
                f = tar.extractfile(m)
                for raw in f:
                    if not raw.startswith(b"REMARK"):
                        if raw.startswith(b"ATOM"):
                            atom_lines += 1
                        continue
                    line = raw.decode("utf-8", "replace").strip()
                    if line.startswith('REMARK FILENAME="'):
                        if rec.get("filename"):
                            rows.append(rec)
                        rec = {"filename": line.split('"')[1], "run": run}
                    elif line.startswith("REMARK HADDOCK run for "):
                        run = line.split("for ", 1)[1].strip()
                        rec["run"] = run
                    elif line.startswith("REMARK energies:"):
                        p = line.split(":", 1)[1].split(",")
                        if len(p) >= 8:
                            rec["total"] = num(p[0]); rec["vdw"] = num(p[5])
                            rec["elec"] = num(p[6]);  rec["air"] = num(p[7])
                    elif line.startswith("REMARK Desolvation energy:"):
                        rec["desolvation"] = num(line.split(":", 1)[1])
                    elif line.startswith("REMARK Internal energy free molecules:"):
                        rec["internal_free"] = num(line.split(":", 1)[1])
                    elif line.startswith("REMARK Internal energy complex:"):
                        rec["internal_complex"] = num(line.split(":", 1)[1])
                    elif line.startswith("REMARK Binding energy:"):
                        rec["binding"] = num(line.split(":", 1)[1])
                    elif line.startswith("REMARK buried surface area:"):
                        rec["buried_surface"] = num(line.split(":", 1)[1])
                if rec.get("filename"):
                    rows.append(rec)
                break
            if not found:
                return (archive, ctype, key, pkd, 0, "", "", "no_dock_pdb")
    except Exception as e:
        return (archive, ctype, key, pkd, 0, "", "", "error: %s" % e)

    with open(out_path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for i, r in enumerate(rows, 1):
            r["pose_index"] = i
            w.writerow({k: r.get(k, "") for k in FIELDS})
    binding = [r["binding"] for r in rows if r.get("binding") != ""]
    if not binding:
        return (archive, ctype, key, pkd, len(rows), "", "", "no_binding")
    best = sorted(binding)[:10]
    return (archive, ctype, key, pkd, len(rows), "%.3f" % min(binding),
            "%.3f" % (sum(best) / len(best)), "ok")

if __name__ == "__main__":
    seen, by_type = set(), collections.defaultdict(list)
    for r in csv.DictReader(open(MAP, newline="")):
        if r["chain_match"] != "exact" or r["split"] not in ("train", "val"):
            continue
        if r["pKd"] in ("", None) or r["archive"] in seen:
            continue
        seen.add(r["archive"])
        by_type[r["complex_type"]].append((r["archive"], r["complex_type"],
                                           r["complex_key"], r["pKd"]))
    jobs = []
    for t in sorted(by_type):
        items = sorted(by_type[t])
        step = max(1, len(items) // WANT)
        jobs += items[::step][:WANT]
    print("archives to read :", len(jobs), flush=True)

    with multiprocessing.Pool(WORKERS) as pool:
        results = []
        for res in pool.imap_unordered(one, jobs):
            print("  %-20s poses %-7s best %-10s %s" % (res[0], res[4], res[5], res[7]), flush=True)
            results.append(res)

    with open(SUMM, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["archive", "complex_type", "complex_key", "pKd", "n_poses",
                    "min_binding", "mean_best10_binding", "status"])
        for r in sorted(results):
            w.writerow(r)
    print()
    print("per-complex tables :", DEST)
    print("summary written    :", SUMM)
