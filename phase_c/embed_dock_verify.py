import csv, os
import numpy as np

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"

ids = [x.strip() for x in open(os.path.join(PC, "emb_docking.ids.txt")) if x.strip()]
X = np.load(os.path.join(PC, "emb_docking.npy"))
print("matrix:", X.shape, " ids:", len(ids), " distinct ids:", len(set(ids)))
print("non-finite values:", int((~np.isfinite(X)).sum()))
print("all-zero rows:", int((np.abs(X).sum(axis=1) == 0).sum()))

fa = [l[1:].split()[0] for l in open(os.path.join(PC, "docking_proteins.fasta")) if l.startswith(">")]
print("fasta order identical to ids:", fa == ids)

have = set(ids)
rows = list(csv.DictReader(open(os.path.join(PC, "docking_complex_proteins.csv"), newline="")))
miss = [r["complex"] for r in rows if not set(x for x in r["protein_ids"].split("|") if x) <= have]
print("complexes with a protein lacking an embedding:", len(miss), miss[:5])

n = np.linalg.norm(X, axis=1)
print("vector norm  min %.3f  median %.3f  max %.3f" % (n.min(), np.median(n), n.max()))
d = X[:200] @ X[:200].T / np.outer(n[:200], n[:200])
print("cosine similarity off-diagonal, first 200: mean %.3f  max %.3f"
      % ((d.sum() - np.trace(d)) / (200 * 199), (d - np.eye(200) * 2).max()))
