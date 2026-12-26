import tarfile, csv, collections, statistics, os, sys, time

SRC_DIR = os.environ.get("DOCK_SRC", "/data/public/ppi_data/ppi_docked001")
OUT_DIR = os.environ.get("DOCK_OUT", "/home/zaman/Projects/ppi-data/phase_c/dock_energies")
SUMMARY = os.path.join(OUT_DIR, "summary.csv")
N_TEST = int(sys.argv[1]) if len(sys.argv) > 1 else 3

FIELDS = ["pose_index", "filename", "run", "total", "vdw", "elec", "air",
          "desolvation", "internal_free", "internal_complex", "binding",
          "buried_surface"]
SUM_FIELDS = ["complex", "archive_mb", "dock_pdb_mb", "poses", "distinct_filenames",
              "binding_min", "binding_max", "binding_mean", "binding_positive",
              "missing_binding", "seconds", "status"]

def num(text):
    try:
        return float(text.strip().rstrip(","))
    except ValueError:
        return ""

def process(archive):
    name = os.path.basename(archive).replace(".tar.gz", "")
    out_path = os.path.join(OUT_DIR, "dock_energies_%s.csv" % name)
    t0 = time.time()
    res = {"complex": name, "archive_mb": round(os.path.getsize(archive) / 1048576),
           "dock_pdb_mb": "", "status": "no dock.pdb found"}
    names, binding = set(), []
    n, missing = 0, 0
    with open(out_path, "w", newline="") as out:
        w = csv.DictWriter(out, fieldnames=FIELDS)
        w.writeheader()
        rec, run = {}, ""
        def flush():
            nonlocal rec, n, missing
            if rec.get("filename"):
                n += 1
                rec["pose_index"] = n
                w.writerow({k: rec.get(k, "") for k in FIELDS})
                names.add(rec["filename"])
                b = rec.get("binding", "")
                if b == "":
                    missing += 1
                else:
                    binding.append(float(b))
            rec = {}
        with tarfile.open(archive, "r|gz") as tar:
            for m in tar:
                if not m.name.endswith("dock.pdb"):
                    continue
                res["dock_pdb_mb"] = round(m.size / 1048576)
                print("  reading", m.name, "%.0f MB" % (m.size / 1048576), flush=True)
                f = tar.extractfile(m)
                for raw in f:
                    if not raw.startswith(b"REMARK"):
                        continue
                    line = raw.decode("utf-8", "replace").strip()
                    if line.startswith('REMARK FILENAME="'):
                        flush()
                        rec["filename"] = line.split('"')[1]
                        rec["run"] = run
                    elif line.startswith("REMARK HADDOCK run for "):
                        run = line.split("for ", 1)[1].strip()
                        rec["run"] = run
                    elif line.startswith("REMARK energies:"):
                        p = line.split(":", 1)[1].split(",")
                        if len(p) >= 8:
                            rec["total"] = num(p[0])
                            rec["vdw"] = num(p[5])
                            rec["elec"] = num(p[6])
                            rec["air"] = num(p[7])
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
                flush()
                res["status"] = "ok"
                break
    res.update({"poses": n, "distinct_filenames": len(names), "missing_binding": missing,
                "seconds": round(time.time() - t0)})
    if binding:
        res.update({"binding_min": round(min(binding), 2), "binding_max": round(max(binding), 2),
                    "binding_mean": round(statistics.mean(binding), 2),
                    "binding_positive": sum(1 for x in binding if x > 0)})
    return res

all_arch = sorted(a for a in os.listdir(SRC_DIR)
                  if a.endswith(".tar.gz") and not a.startswith("2"))
step = max(1, len(all_arch) // N_TEST)
chosen = [all_arch[i * step] for i in range(N_TEST)]
print("full-form archives available:", len(all_arch))
print("test complexes:", ", ".join(c.replace(".tar.gz", "") for c in chosen))

rows = []
for a in chosen:
    print("processing", a, flush=True)
    try:
        r = process(os.path.join(SRC_DIR, a))
    except Exception as e:
        r = {"complex": a.replace(".tar.gz", ""), "status": "error: %s" % e}
    rows.append(r)
    print("  ->", r, flush=True)

with open(SUMMARY, "w", newline="") as s:
    w = csv.DictWriter(s, fieldnames=SUM_FIELDS)
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in SUM_FIELDS})
print("written:", SUMMARY)
