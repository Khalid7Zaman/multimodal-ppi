#!/usr/bin/env python3
"""Build the per-complex auxiliary-target table from the extracted pose tables.
One row per complex. For each kept term: 1st-percentile best, mean of the best
one per cent, median and interquartile spread. Set LIMIT to test on a few.
Author: Khalid Zaman (RAP). Supervisor: Prof. Zhaoxi Sun, SUAT."""
import csv, glob, os, statistics as stats
BASE = os.path.expanduser("~/Projects/ppi-data/phase_c")
DIRS = ["dock_energies", "dock_energies_small", "dock_energies_004", "dock_energies_005"]
OUT = os.path.join(BASE, os.environ.get("TARGET_OUT", "pose_targets.csv"))
LIMIT = int(os.environ.get("LIMIT", "0"))
SENT = -999999.0
READ = ["vdw", "elec", "air", "desolvation", "binding", "buried_surface"]
TERMS = ["vdw", "elec", "air", "desolvation", "binding", "buried_surface", "internal_diff"]
HIGH = {"buried_surface", "air"}
STATS = ["tail1", "mean_tail1pct", "median", "iqr"]

def q(v, p):
    return v[min(len(v) - 1, max(0, int(round(p * (len(v) - 1)))))]

def summarise(values, high):
    v = sorted(values)
    k = max(1, len(v) // 100)
    out = [q(v, 0.99 if high else 0.01), stats.fmean(v[-k:] if high else v[:k]),
           stats.median(v), q(v, 0.75) - q(v, 0.25)]
    return [round(x, 4) for x in out]

def one(path):
    vals = {t: [] for t in TERMS}
    n = clash = sent = air_nz = 0
    for row in csv.DictReader(open(path, newline="")):
        try:
            v = {k: float(row[k]) for k in READ + ["internal_free", "internal_complex"]}
        except (TypeError, ValueError, KeyError):
            continue
        n += 1
        if v["vdw"] > 100 or v["binding"] > 1000:
            clash += 1
            continue
        if v["air"] != 0.0:
            air_nz += 1
        if v["buried_surface"] == SENT:
            sent += 1
        else:
            vals["buried_surface"].append(v["buried_surface"])
        for t in ("vdw", "elec", "air", "desolvation", "binding"):
            vals[t].append(v[t])
        vals["internal_diff"].append(v["internal_complex"] - v["internal_free"])
    return vals, n, clash, sent, air_nz

def main():
    cols = ["complex", "pdb_code", "source", "poses", "poses_used", "clash_dropped",
            "bsa_missing", "air_nonzero"]
    for t in TERMS:
        cols += ["%s_%s" % (t, s) for s in STATS]
    seen, rows, failed = set(), [], []
    for d in DIRS:
        files = sorted(glob.glob(os.path.join(BASE, d, "dock_energies_*.csv")))
        if LIMIT:
            files = files[:LIMIT]
        print("%-22s files: %d" % (d, len(files)), flush=True)
        for i, path in enumerate(files, 1):
            name = os.path.basename(path)[14:-4]
            if name in seen:
                print("  duplicate, kept earlier source:", name, flush=True)
                continue
            try:
                vals, n, clash, sent, air_nz = one(path)
                if not vals["vdw"]:
                    raise ValueError("no usable poses")
                r = [name, name[:4], d, n, len(vals["vdw"]), clash, sent, air_nz]
                for t in TERMS:
                    r += summarise(vals[t], t in HIGH) if vals[t] else ["", "", "", ""]
                rows.append(r)
                seen.add(name)
            except Exception as exc:
                failed.append((name, repr(exc)))
                print("  FAILED", name, repr(exc), flush=True)
            if i % 200 == 0:
                print("   ...%d of %d in %s" % (i, len(files), d), flush=True)
    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        w.writerows(rows)
    print("\ncomplexes written: %d   distinct pdb codes: %d   failures: %d"
          % (len(rows), len({r[1] for r in rows}), len(failed)))
    print("written:", OUT)

main()
