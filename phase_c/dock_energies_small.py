#!/usr/bin/env python3
"""Pose-energy extraction for the small-form HADDOCK archives (names starting
with "2") in the docking collection.  These hold many individual pose PDB files
under <complex>/run_example*/<run>/run1/structures/it1[/water]/ instead of one
concatenated dock.pdb, so dock_energies_batch.py skips them.  The energy terms
live in each pose file's REMARK header and are written out with exactly the same
columns as the large-archive extraction."""
import os, re, sys, csv, time, tarfile

SRC_DIR = os.environ.get("DOCK_SRC", "/data/public/ppi_data/ppi_docked001")
OUT_DIR = os.environ.get("DOCK_OUT", "/home/zaman/Projects/ppi-data/phase_c/dock_energies_small")

POSE_RE = re.compile(r"/structures/it1(?:/water)?/[^/]+\.pdb$")
COLS = ["pose_index", "filename", "run", "total", "vdw", "elec", "air",
        "desolvation", "internal_free", "internal_complex", "binding",
        "buried_surface"]
SUM_COLS = ["complex", "archive_mb", "dock_pdb_mb", "poses", "distinct_filenames",
            "binding_min", "binding_max", "binding_mean", "binding_positive",
            "missing_binding", "seconds", "status"]

def num(s):
    try:
        return float(s.strip())
    except Exception:
        return None

def parse_header(text):
    r = dict.fromkeys(COLS[3:])
    for line in text.splitlines():
        if not line.startswith("REMARK"):
            if line.startswith(("ATOM", "HETATM")):
                break
            continue
        if line.startswith("REMARK energies:"):
            parts = line.split(":", 1)[1].split(",")
            if len(parts) >= 8:
                r["total"], r["vdw"] = num(parts[0]), num(parts[5])
                r["elec"], r["air"] = num(parts[6]), num(parts[7])
        elif line.startswith("REMARK Desolvation energy:"):
            r["desolvation"] = num(line.split(":", 1)[1])
        elif line.startswith("REMARK Internal energy free molecules:"):
            r["internal_free"] = num(line.split(":", 1)[1])
        elif line.startswith("REMARK Internal energy complex:"):
            r["internal_complex"] = num(line.split(":", 1)[1])
        elif line.startswith("REMARK Binding energy:"):
            r["binding"] = num(line.split(":", 1)[1])
        elif line.startswith("REMARK buried surface area:"):
            r["buried_surface"] = num(line.split(":", 1)[1])
    return r

def process(archive):
    name = os.path.basename(archive).replace(".tar.gz", "")
    t0 = time.time()
    res = {"complex": name, "archive_mb": round(os.path.getsize(archive) / 1048576),
           "dock_pdb_mb": "", "status": "ok"}
    rows, bindings, missing = [], [], 0
    with tarfile.open(archive, "r:gz") as tf:
        for m in tf:
            if not m.isfile() or not POSE_RE.search(m.name):
                continue
            fh = tf.extractfile(m)
            if fh is None:
                continue
            head = fh.read(8192).decode("utf-8", "replace")
            r = parse_header(head)
            r["pose_index"] = len(rows)
            r["filename"] = os.path.basename(m.name)
            parts = m.name.split("/structures/")
            stage = "water" if "/water/" in m.name else "it1"
            r["run"] = parts[0].split("/", 1)[1] + "/" + stage if "/" in parts[0] else stage
            if r["binding"] is None:
                missing += 1
            else:
                bindings.append(r["binding"])
            rows.append(r)
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "dock_energies_%s.csv" % name), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in COLS})
    res["poses"] = len(rows)
    res["distinct_filenames"] = len({r["filename"] for r in rows})
    res["missing_binding"] = missing
    if bindings:
        res["binding_min"] = round(min(bindings), 3)
        res["binding_max"] = round(max(bindings), 3)
        res["binding_mean"] = round(sum(bindings) / len(bindings), 3)
        res["binding_positive"] = sum(1 for b in bindings if b > 0)
    if not rows:
        res["status"] = "error: no pose files found"
    res["seconds"] = round(time.time() - t0)
    return res

all_arch = sorted(a for a in os.listdir(SRC_DIR)
                  if a.endswith(".tar.gz") and a.startswith("2"))
limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(all_arch)
chosen = all_arch[:limit]
print("source:", SRC_DIR, flush=True)
print("small-form archives available:", len(all_arch), flush=True)
print("processing:", len(chosen), flush=True)
results = []
for i, a in enumerate(chosen, 1):
    print("[%d/%d] %s" % (i, len(chosen), a), flush=True)
    try:
        r = process(os.path.join(SRC_DIR, a))
    except Exception as e:
        r = {"complex": a.replace(".tar.gz", ""), "status": "error: %s" % e}
    print("   ", r.get("status"), r.get("poses"), "poses", r.get("seconds"), "s", flush=True)
    results.append(r)
os.makedirs(OUT_DIR, exist_ok=True)
path = os.path.join(OUT_DIR, "summary.csv")
with open(path, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=SUM_COLS)
    w.writeheader()
    for r in results:
        w.writerow({k: r.get(k, "") for k in SUM_COLS})
print("written:", path, flush=True)
