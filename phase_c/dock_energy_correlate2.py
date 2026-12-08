import csv, os, math
from scipy.stats import pearsonr, spearmanr

SUMMS = ["/home/zaman/Projects/ppi-data/phase_c/dock_energy_summary.csv",
         "/home/zaman/Projects/ppi-data/phase_c/dock_energy_summary2.csv"]
DEST  = "/home/zaman/Projects/ppi-data/phase_c/dock_energies"
AFF   = "/home/zaman/Projects/ppi-data/phase_c/affinity_complexes_chainaware.csv"
OUT   = "/home/zaman/Projects/ppi-data/phase_c/dock_energy_correlation2.csv"

size = {}
for r in csv.DictReader(open(AFF, newline="")):
    try:
        size[r["complex_key"]] = sum(int(x) for x in r["chain_lengths"].split(";") if x)
    except ValueError:
        pass

def boltzmann(vals, scale):
    lo = min(vals)
    s = sum(math.exp(-(v - lo) / scale) for v in vals) / len(vals)
    return lo - scale * math.log(s)

seen, rows = set(), []
for summ in SUMMS:
    if not os.path.exists(summ):
        continue
    for r in csv.DictReader(open(summ, newline="")):
        if r["status"] not in ("ok", "already_done") or not r["pKd"]:
            continue
        if r["archive"] in seen:
            continue
        path = os.path.join(DEST, r["archive"].replace(".tar.gz", "") + ".csv")
        if not os.path.exists(path) or r["complex_key"] not in size:
            continue
        seen.add(r["archive"])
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
        n_res = size[r["complex_key"]]
        rows.append({
            "archive": r["archive"], "complex_type": r["complex_type"],
            "pKd": float(r["pKd"]), "n_poses": len(binding), "n_residues": n_res,
            "min_binding": min(binding),
            "mean_best10": sum(binding[i] for i in b10) / len(b10),
            "mean_all": sum(binding) / len(binding),
            "boltz_5": boltzmann(binding, 5.0),
            "boltz_25": boltzmann(binding, 25.0),
            "min_binding_per_res": min(binding) / n_res,
            "mean_best10_per_res": (sum(binding[i] for i in b10) / len(b10)) / n_res,
            "min_vdw": min(vdw), "min_elec": min(elec),
            "mean_bsa_best10": sum(bsa[i] for i in b10) / len(b10),
            "mean_bsa_best10_per_res": (sum(bsa[i] for i in b10) / len(b10)) / n_res,
        })

with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    for r in rows:
        w.writerow(r)

y = [r["pKd"] for r in rows]
z = [float(r["n_residues"]) for r in rows]
keys = [k for k in rows[0] if k not in ("archive", "complex_type", "pKd", "n_poses", "n_residues")]

print("complexes in the correlation :", len(rows))
print("measured pKd  : %.2f to %.2f" % (min(y), max(y)))
print("size (residues): %d to %d" % (int(min(z)), int(max(z))))
print("size vs pKd    : Pearson %.3f" % pearsonr(z, y)[0])
print()
print("%-26s %8s %8s %9s %9s" % ("summary", "Pear", "Spear", "vs size", "partial"))
for k in keys:
    x = [r[k] for r in rows]
    rxy = pearsonr(x, y)[0]
    rxz = pearsonr(x, z)[0]
    ryz = pearsonr(z, y)[0]
    den = math.sqrt((1 - rxz ** 2) * (1 - ryz ** 2))
    part = (rxy - rxz * ryz) / den if den > 0 else float("nan")
    print("%-26s %8.3f %8.3f %9.3f %9.3f" % (k, rxy, spearmanr(x, y)[0], rxz, part))

print()
for t in sorted({r["complex_type"] for r in rows}):
    sub = [r for r in rows if r["complex_type"] == t]
    if len(sub) < 5:
        print("%-18s n %d : too few to correlate" % (t, len(sub)))
        continue
    ys = [r["pKd"] for r in sub]
    print("%-18s n %d : min_binding %.3f | mean_best10 %.3f | bsa_best10 %.3f"
          % (t, len(sub),
             pearsonr([r["min_binding"] for r in sub], ys)[0],
             pearsonr([r["mean_best10"] for r in sub], ys)[0],
             pearsonr([r["mean_bsa_best10"] for r in sub], ys)[0]))
print()
print("written :", OUT)
