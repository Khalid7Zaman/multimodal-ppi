import tarfile, time, os, sys
ARCHIVES = [
 "/data/public/ppi_data/ppi_docked001/3a67_YLH.tar.gz",
 "/data/public/ppi_data/ppi_docked001/2a0l_ACD.tar.gz",
 "/data/public/ppi_data/ppi_docked004/5w08_FMN.tar.gz",
 "/data/public/ppi_data/ppi_docked005/7mww_EHL.tar.gz",
]
for a in ARCHIVES:
    print("==", a, "%.1f GB" % (os.path.getsize(a)/1e9)); sys.stdout.flush()
    t0 = time.time(); names = []
    with tarfile.open(a, "r:gz") as tf:
        for i, m in enumerate(tf):
            names.append((i, m.name))
            if i >= 11: break
    for i, n in names: print("   %3d %s" % (i, n))
    print("   [first 12 members in %.2f s]" % (time.time()-t0)); sys.stdout.flush()
