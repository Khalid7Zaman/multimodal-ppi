import csv, os, re, sys, tarfile, time

ROOT = "/data/public/ppi_data"
SRC2DIR = {
 "dock_energies": "ppi_docked001",
 "dock_energies_small": "ppi_docked001",
 "dock_energies_004": "ppi_docked004",
 "dock_energies_005": "ppi_docked005",
}
TAB = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c/pose_targets.csv"
OUT_DIR = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c/ref_chains"
AA3 = {"ALA":"A","ARG":"R","ASN":"N","ASP":"D","CYS":"C","GLN":"Q","GLU":"E",
 "GLY":"G","HIS":"H","ILE":"I","LEU":"L","LYS":"K","MET":"M","PHE":"F",
 "PRO":"P","SER":"S","THR":"T","TRP":"W","TYR":"Y","VAL":"V",
 "MSE":"M","HSD":"H","HSE":"H","HSP":"H","SEC":"U","PYL":"O"}

def segments(text):
    out, cur, seen = [], [], set()
    for line in text.splitlines():
        if line.startswith("TER"):
            if cur:
                out.append("".join(cur)); cur, seen = [], set()
            continue
        if not line.startswith(("ATOM", "HETATM")):
            continue
        res = line[17:20].strip()
        if res not in AA3:
            continue
        key = line[22:27]
        if key in seen:
            continue
        seen.add(key); cur.append(AA3[res])
    if cur:
        out.append("".join(cur))
    return out

def name_chains(name):
    m = re.match(r"^[0-9a-zA-Z]{4}_?([A-Za-z]*)$", name)
    return list(m.group(1)) if m else []

rows = list(csv.DictReader(open(TAB, newline="")))
nt = int(os.environ.get("NT") or os.environ.get("SLURM_ARRAY_TASK_COUNT", "1"))
ti = int(os.environ.get("TI") or os.environ.get("SLURM_ARRAY_TASK_ID", "0"))
mine = [r for i, r in enumerate(rows) if i % nt == ti]
os.makedirs(OUT_DIR, exist_ok=True)
fh = open(os.path.join(OUT_DIR, "ref_chains_%02d.csv" % ti), "w", newline="")
w = csv.writer(fh)
w.writerow(["complex","pdb_code","source","member","seg_index","chain",
            "n_res","n_seg","name_chains","chains_match","sequence"])
print("task %d of %d: %d complexes" % (ti, nt, len(mine))); sys.stdout.flush()
ok = fail = mism = 0
for k, r in enumerate(mine):
    name, src = r["complex"], r["source"]
    a = os.path.join(ROOT, SRC2DIR[src], name + ".tar.gz")
    letters = name_chains(name)
    t0 = time.time(); got = 0
    try:
        with tarfile.open(a, "r:gz") as tf:
            for m in tf:
                b = m.name.split("/")[-1]
                if b in ("ref.i.pdb", "ref.com.pdb") and m.isfile():
                    segs = segments(tf.extractfile(m).read().decode("utf8", "replace"))
                    match = (b == "ref.com.pdb" and len(segs) == len(letters) and letters != [])
                    if b == "ref.com.pdb" and not match:
                        mism += 1
                    for j, s in enumerate(segs):
                        w.writerow([name, r["pdb_code"], src, b, j,
                                    letters[j] if match else "",
                                    len(s), len(segs), "".join(letters),
                                    int(match), s])
                    got += 1
                    if got == 2:
                        break
        ok += 1
    except Exception as e:
        fail += 1
        print("FAIL", name, type(e).__name__, e); sys.stdout.flush()
    if k % 25 == 0:
        print("  %d/%d %s %.1fs" % (k+1, len(mine), name, time.time()-t0)); sys.stdout.flush()
fh.close()
print("task %d done: ok %d fail %d name-mismatch %d" % (ti, ok, fail, mism))
