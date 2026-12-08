import tarfile, csv, collections, statistics

SRC = "/data/public/ppi_data/ppi_docked001/5d93_DFE.tar.gz"
OUT = "/home/zaman/Projects/ppi-data/phase_c/dock_energies_5d93_DFE.csv"

FIELDS = ["pose_index", "filename", "run", "total", "vdw", "elec", "air",
          "desolvation", "internal_free", "internal_complex", "binding",
          "buried_surface"]

def num(text):
    try:
        return float(text.strip().rstrip(","))
    except ValueError:
        return ""

out = open(OUT, "w", newline="")
w = csv.DictWriter(out, fieldnames=FIELDS)
w.writeheader()

rec = {}
n = 0
run = ""
rows_by_name = collections.defaultdict(set)
binding = []

def flush():
    global rec, n
    if rec.get("filename"):
        n += 1
        rec["pose_index"] = n
        w.writerow({k: rec.get(k, "") for k in FIELDS})
        b = rec.get("binding", "")
        if b != "":
            rows_by_name[rec["filename"]].add(round(float(b), 4))
            binding.append(float(b))
    rec = {}

with tarfile.open(SRC, "r|gz") as tar:
    for m in tar:
        if not m.name.endswith("dock.pdb"):
            continue
        print("reading", m.name, "%.0f MB" % (m.size / 1048576), flush=True)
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
        break
out.close()

reps = collections.Counter(len(v) for v in rows_by_name.values())
print()
print("pose blocks written      :", n)
print("distinct FILENAME values :", len(rows_by_name))
print("distinct binding values per filename (how many names have each count):")
for k in sorted(reps):
    print("   %3d distinct value(s) : %d names" % (k, reps[k]))
if binding:
    print()
    print("binding energy over all blocks: min %.2f  max %.2f  mean %.2f  positive %d of %d"
          % (min(binding), max(binding), statistics.mean(binding),
             sum(1 for x in binding if x > 0), len(binding)))
print("written :", OUT)
