import os
import numpy as np

PC = "/home/zaman/Projects/PPI_Project/ppi-data/phase_c"
ids = [x.strip() for x in open(os.path.join(PC, "emb_docking.ids.txt")) if x.strip()]
X = np.load(os.path.join(PC, "emb_docking.npy")).astype(np.float32)
X /= np.linalg.norm(X, axis=1, keepdims=True)

seq, cur = {}, None
for line in open(os.path.join(PC, "docking_proteins.fasta")):
    line = line.strip()
    if line.startswith(">"):
        cur = line[1:].split()[0]; seq[cur] = ""
    elif cur:
        seq[cur] += line

n, B, pairs = len(ids), 1000, []
for i in range(0, n, B):
    S = X[i:i+B] @ X.T
    for a in range(S.shape[0]):
        gi = i + a
        S[a, gi] = -1
        for gj in np.where(S[a] > 0.9999)[0]:
            if gj > gi:
                pairs.append((gi, int(gj), float(S[a, gj])))
print("pairs with cosine > 0.9999:", len(pairs))
same_len = sum(1 for a, b, _ in pairs if len(seq[ids[a]]) == len(seq[ids[b]]))
print("of those, equal length:", same_len)
for a, b, c in pairs[:8]:
    sa, sb = seq[ids[a]], seq[ids[b]]
    d = sum(1 for x, y in zip(sa, sb) if x != y) if len(sa) == len(sb) else None
    print("  %s(%d) ~ %s(%d) cos %.6f  mismatches: %s"
          % (ids[a], len(sa), ids[b], len(sb), c, d))
