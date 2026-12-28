#!/usr/bin/env python3
"""Quantify the data-quality issues found in the pose-term census: the
-999999 placeholder in buried_surface, and the physically meaningless clash
poses in the energy terms.  Streams every per-complex CSV once, counting
affected poses overall, per source and per complex, so that a filtering rule can
be chosen on evidence rather than assumption.  Reads only; writes two reports."""
import os, csv

BASE = "/home/zaman/Projects/ppi-data/phase_c"
SOURCES = [("part1_large", "dock_energies"), ("part1_small", "dock_energies_small"),
           ("part4", "dock_energies_004"), ("part5", "dock_energies_005")]
SENTINEL = -999999.0

seen, files = {}, []
for tag, d in SOURCES:
    path = os.path.join(BASE, d)
    for fn in sorted(os.listdir(path)):
        if not fn.startswith("dock_energies_") or not fn.endswith(".csv"):
            continue
        name = fn[len("dock_energies_"):-4]
        if name in seen:
            continue
        seen[name] = tag
        files.append((tag, name, os.path.join(path, fn)))
print("complexes to read:", len(files), flush=True)

tot = {"poses": 0, "bs_sentinel": 0, "bs_negative": 0, "vdw_pos": 0,
       "vdw_gt100": 0, "bind_pos": 0, "bind_gt1000": 0, "air_gt100": 0,
       "total_pos": 0}
by_source = {}
per_complex = []
for k, (tag, name, path) in enumerate(files, 1):
    c = dict.fromkeys(tot, 0)
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            c["poses"] += 1
            try:
                bs = float(row["buried_surface"])
                if bs == SENTINEL:
                    c["bs_sentinel"] += 1
                elif bs < 0:
                    c["bs_negative"] += 1
            except (TypeError, ValueError):
                pass
            def g(col):
                try:
                    return float(row[col])
                except (TypeError, ValueError):
                    return None
            v, b, a, t = g("vdw"), g("binding"), g("air"), g("total")
            if v is not None and v > 0: c["vdw_pos"] += 1
            if v is not None and v > 100: c["vdw_gt100"] += 1
            if b is not None and b > 0: c["bind_pos"] += 1
            if b is not None and b > 1000: c["bind_gt1000"] += 1
            if a is not None and a > 100: c["air_gt100"] += 1
            if t is not None and t > 0: c["total_pos"] += 1
    for key in tot:
        tot[key] += c[key]
    bs_t = by_source.setdefault(tag, dict.fromkeys(tot, 0))
    for key in tot:
        bs_t[key] += c[key]
    per_complex.append((tag, name, c))
    if k % 250 == 0:
        print("  %d/%d complexes" % (k, len(files)), flush=True)

KEYS = ["poses", "bs_sentinel", "bs_negative", "vdw_pos", "vdw_gt100",
        "bind_pos", "bind_gt1000", "air_gt100", "total_pos"]
print("\n--- overall ---", flush=True)
for key in KEYS:
    pct = 100.0*tot[key]/tot["poses"] if tot["poses"] else 0.0
    print("%-13s %12d  %7.3f%%" % (key, tot[key], pct), flush=True)
print("\n--- by source ---", flush=True)
for tag in sorted(by_source):
    c = by_source[tag]
    print("%-12s poses=%d bs_sentinel=%d (%.3f%%) vdw_pos=%d bind_pos=%d"
          % (tag, c["poses"], c["bs_sentinel"],
             100.0*c["bs_sentinel"]/c["poses"] if c["poses"] else 0.0,
             c["vdw_pos"], c["bind_pos"]), flush=True)
aff = [x for x in per_complex if x[2]["bs_sentinel"] > 0]
print("\ncomplexes with any buried_surface placeholder: %d of %d"
      % (len(aff), len(per_complex)), flush=True)
full = [x for x in aff if x[2]["bs_sentinel"] == x[2]["poses"]]
print("complexes where every pose is affected: %d" % len(full), flush=True)
for tag, name, c in aff[:10]:
    print("   %-12s %-12s %d of %d" % (tag, name, c["bs_sentinel"], c["poses"]), flush=True)
out = os.path.join(BASE, "pose_quality_by_complex.csv")
with open(out, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["source", "complex"] + KEYS)
    for tag, name, c in per_complex:
        w.writerow([tag, name] + [c[k] for k in KEYS])
print("\nwritten:", out, flush=True)
