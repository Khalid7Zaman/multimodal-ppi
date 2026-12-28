#!/usr/bin/env python3
"""Probe the extracted pose tables to settle the auxiliary-target definition.
Read-only. Summarises every energy term per complex and reports how much each
summary moves between two halves of the same complex's poses.
Author: Khalid Zaman (RAP). Supervisor: Prof. Zhaoxi Sun, SUAT."""
import csv, glob, os, statistics as stats
BASE = os.path.expanduser("~/Projects/ppi-data/phase_c")
DIRS = ["dock_energies", "dock_energies_small", "dock_energies_004", "dock_energies_005"]
OUT = os.path.join(BASE, "pose_target_probe.csv")
PER_DIR, SENT = 2, -999999.0
RAW = ["total", "vdw", "elec", "air", "desolvation", "binding", "buried_surface"]
TERMS = RAW + ["internal_diff"]
HIGH = {"buried_surface"}

def load(path):
    vals, n, clash, sent = {t: [] for t in TERMS}, 0, 0, 0
    for row in csv.DictReader(open(path, newline="")):
        try:
            v = {k: float(row[k]) for k in RAW + ["internal_free", "internal_complex"]}
        except (TypeError, ValueError, KeyError):
            continue
        n += 1
        if v["vdw"] > 100 or v["binding"] > 1000:
            clash += 1
            continue
        for t in RAW:
            if t == "buried_surface" and v[t] == SENT:
                sent += 1
            else:
                vals[t].append(v[t])
        vals["internal_diff"].append(v["internal_complex"] - v["internal_free"])
    return vals, n, clash, sent

def q(v, p):
    return v[min(len(v) - 1, max(0, int(round(p * (len(v) - 1)))))] if v else float("nan")

def summ(values, high):
    if not values:
        return {}
    v = sorted(values)
    k = max(1, len(v) // 100)
    return {"extreme": v[-1] if high else v[0], "p1_best": q(v, 0.99 if high else 0.01),
            "mean_best1pct": stats.fmean(v[-k:] if high else v[:k]),
            "median": stats.median(v), "iqr": q(v, 0.75) - q(v, 0.25)}

def drift(a, b, k):
    s = (abs(a[k]) + abs(b[k])) / 2
    return abs(a[k] - b[k]) / s if s > 1e-12 else 0.0

def main():
    files = []
    for d in DIRS:
        f = sorted(glob.glob(os.path.join(BASE, d, "dock_energies_*.csv")))
        print("%-22s files: %d" % (d, len(f)))
        files += [(d, p) for p in f[:PER_DIR]]
    rows = []
    for d, path in files:
        name = os.path.basename(path)[14:-4]
        vals, n, clash, sent = load(path)
        print("\n== %s (%s) poses=%d clash=%d bsa_sentinel=%d" % (name, d, n, clash, sent))
        for t in TERMS:
            s = summ(vals[t], t in HIGH)
            if not s:
                print("  %-14s no usable values" % t)
                continue
            a, b = summ(vals[t][0::2], t in HIGH), summ(vals[t][1::2], t in HIGH)
            dr = {k: drift(a, b, k) for k in s}
            print("  %-14s best %11.2f p1 %11.2f best1%% %11.2f med %11.2f iqr %9.2f | drift %.3f %.3f %.3f %.3f %.3f"
                  % (t, s["extreme"], s["p1_best"], s["mean_best1pct"], s["median"], s["iqr"],
                     dr["extreme"], dr["p1_best"], dr["mean_best1pct"], dr["median"], dr["iqr"]))
            r = {"complex": name, "source": d, "poses": n, "clash": clash, "bsa_sentinel": sent,
                 "term": t, "n_used": len(vals[t])}
            r.update(s)
            r.update({"drift_" + k: dr[k] for k in s})
            rows.append(r)
    if rows:
        with open(OUT, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)
        print("\nwritten:", OUT, "rows:", len(rows))

main()
