import tarfile
a = "/data/public/ppi_data/ppi_docked001/3a67_YLH.tar.gz"
with tarfile.open(a, "r:gz") as tf:
    for m in tf:
        b = m.name.split("/")[-1]
        if b in ("ref.i.pdb", "ref.com.pdb") and m.isfile():
            L = tf.extractfile(m).read().decode("utf8", "replace").splitlines()
            print("=====", b, len(L), "lines")
            print(" TER lines:", sum(1 for x in L if x.startswith("TER")))
            print(" record types:", sorted({x[:6].strip() for x in L}))
            for x in L[:3]: print("  |" + x)
            for i, x in enumerate(L):
                if x.startswith("TER"):
                    for y in L[max(0,i-1):i+3]: print("  >|" + y)
                    break
