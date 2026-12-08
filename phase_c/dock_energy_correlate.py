import csv, os, math
from scipy.stats import pearsonr, spearmanr

SUMM = "/home/zaman/Projects/ppi-data/phase_c/dock_energy_summary.csv"
DEST = "/home/zaman/Projects/ppi-data/phase_c/dock_energies"
OUT  = "/home/zaman/Projects/ppi-data/phase_c/dock_energy_correlation.csv"

def boltzmann(vals, scale):
    lo = min(vals)
    s = sum(math.exp(-(v - lo) / scale) for v in vals) / len(vals)
    return lo - scale * math.log(s)

rows = []
for r in csv.DictReader(open(SUMM, newline="")):
    if r["status"] != "ok" or not r["pKd"]:
        continue
    path = os.path.join(DEST, r["archive"].replace(".tar.gz", "") + ".csv")
    if not os.path.exists(path):
        continue
    binding, vdw, elec, bsa = [], [], [], []
    for p in csv.DictReader(open(path, newline="")):
        if p["binding"]:
            binding.append(float(p["binding"]))
            vdw.append(float(p["vdw"]) if p["vdw"] else 0.0)
            elec.append(float(p["elec"]) if p["elec"] else 0.0)
            bsa.append(float(p["buried_surface"]) if p["buried_surface"] else 0.0)
    if not binding:
        continue
    order = sorted(range(len(binding)), key=lambda i: binding[i])
    b10 = order[:10]
    b100 = order[:100]
    rows.append({
        "archive": r["archive"], "complex_type": r["complex_type"],
        "pKd": float(r["pKd"]), "n_poses": len(binding),
        "min_binding": min(binding),
        "mean_best10": sum(binding[i] for i in b10) / len(b10),
        "mean_best100": sum(binding[i] for i in b100) / len(b100),
        "mean_all": sum(binding) / len(binding),
        "boltz_0.6": boltzmann(binding, 0.593),
        "boltz_5": boltzmann(binding, 5.0),
        "boltz_25": boltzmann(binding, 25.0),
        "boltz_50": boltzmann(binding, 50.0),
        "min_vdw": min(vdw), "min_elec": min(elec),
        "bsa_at_best": bsa[order[0]],
        "mean_bsa_best10": sum(bsa[i] for i in b10) / len(b10),
    })

keys = [k for k in rows[0] if k not in ("archive", "complex_type", "pKd", "n_poses")]
with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    for r in rows:
        w.writerow(r)

y = [r["pKd"] for r in rows]
print("complexes with both a measured pKd and pose energies :", len(rows))
print("measured pKd range : %.2f to %.2f" % (min(y), max(y)))
print()
print("%-18s %10s %10s" % ("summary", "Pearson", "Spearman"))
for k in keys:
    x = [r[k] for r in rows]
    pr = pearsonr(x, y)[0]
    sr = spearmanr(x, y)[0]
    print("%-18s %10.3f %10.3f" % (k, pr, sr))
print()
print("written :", OUT)
