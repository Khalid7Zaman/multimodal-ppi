#!/usr/bin/env python3
"""Pose-level distribution and correlation of the HADDOCK energy terms over the
whole extracted docking collection.  Every per-complex CSV is streamed once and
only running sums are kept, so no pose data is held in memory.  Values are
centred on the first observation of each term before accumulation, to avoid the
precision loss that would otherwise affect the large internal energies.
Duplicate complexes are resolved by source priority: part 1 first, then 4, 5."""
import os, csv, math

BASE = "/home/zaman/Projects/ppi-data/phase_c"
SOURCES = [("part1_large", "dock_energies"), ("part1_small", "dock_energies_small"),
           ("part4", "dock_energies_004"), ("part5", "dock_energies_005")]
TERMS = ["total", "vdw", "elec", "air", "desolvation", "internal_free",
         "internal_complex", "binding", "buried_surface"]

seen, files = {}, []
for tag, d in SOURCES:
    path = os.path.join(BASE, d)
    for fn in sorted(os.listdir(path)):
        if not fn.startswith("dock_energies_") or not fn.endswith(".csv"):
            continue
        name = fn[len("dock_energies_"):-4]
        if name in seen:
            print("duplicate skipped:", name, "in", tag, "kept from", seen[name], flush=True)
            continue
        seen[name] = tag
        files.append((tag, name, os.path.join(path, fn)))
print("complexes to read:", len(files), flush=True)

n = len(TERMS)
cnt, s1, s2 = [0]*n, [0.0]*n, [0.0]*n
off, lo, hi = [None]*n, [None]*n, [None]*n
sxy = [[0.0]*n for _ in range(n)]
pair_n = [[0]*n for _ in range(n)]
rows_read = 0
for k, (tag, name, path) in enumerate(files, 1):
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            rows_read += 1
            v = []
            for t in TERMS:
                try:
                    v.append(float(row.get(t)))
                except (TypeError, ValueError):
                    v.append(None)
            for i in range(n):
                if v[i] is None:
                    continue
                if off[i] is None:
                    off[i] = v[i]
                if lo[i] is None or v[i] < lo[i]:
                    lo[i] = v[i]
                if hi[i] is None or v[i] > hi[i]:
                    hi[i] = v[i]
                c = v[i] - off[i]
                cnt[i] += 1
                s1[i] += c
                s2[i] += c*c
            for i in range(n):
                if v[i] is None:
                    continue
                for j in range(i, n):
                    if v[j] is None:
                        continue
                    sxy[i][j] += (v[i]-off[i])*(v[j]-off[j])
                    pair_n[i][j] += 1
    if k % 250 == 0:
        print("  %d/%d complexes, %d poses" % (k, len(files), rows_read), flush=True)
print("poses read:", rows_read, flush=True)

mc = [s1[i]/cnt[i] if cnt[i] else 0.0 for i in range(n)]
var = [max(s2[i]/cnt[i] - mc[i]*mc[i], 0.0) if cnt[i] else 0.0 for i in range(n)]
out = os.path.join(BASE, "pose_term_stats.csv")
with open(out, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["term", "n", "mean", "sd", "min", "max"])
    for i, t in enumerate(TERMS):
        mean = (off[i] or 0.0) + mc[i]
        sd = math.sqrt(var[i])
        w.writerow([t, cnt[i], round(mean, 4), round(sd, 4), lo[i], hi[i]])
        print("%-17s n=%-10d mean=%12.4f sd=%12.4f min=%12.3f max=%10.3f"
              % (t, cnt[i], mean, sd, lo[i], hi[i]), flush=True)
cor = os.path.join(BASE, "pose_term_correlation.csv")
with open(cor, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow([""] + TERMS)
    for i in range(n):
        row = [TERMS[i]]
        for j in range(n):
            a, b = (i, j) if i <= j else (j, i)
            N = pair_n[a][b]
            if not N or var[i] <= 0 or var[j] <= 0:
                row.append("")
                continue
            cov = sxy[a][b]/N - mc[i]*mc[j]
            row.append(round(cov/math.sqrt(var[i]*var[j]), 3))
        w.writerow(row)
        print(" ".join("%7s" % str(x) for x in row), flush=True)
print("written:", out, "and", cor, flush=True)
