import tarfile, collections

SRC = "/data/public/ppi_data/ppi_docked001/5d93_DFE.tar.gz"

with tarfile.open(SRC, "r|gz") as tar:
    for m in tar:
        if not m.name.endswith("dock.pdb"):
            continue
        print("member :", m.name)
        print("size   : %.1f MB" % (m.size / 1048576), flush=True)
        f = tar.extractfile(m)
        models = atoms = 0
        prefixes = collections.Counter()
        first = []
        for raw in f:
            line = raw.decode("utf-8", "replace").rstrip()
            if line.startswith("MODEL"):
                models += 1
            elif line.startswith("ATOM"):
                atoms += 1
            elif line.startswith("REMARK"):
                prefixes[line[:42]] += 1
                if models <= 1 and len(first) < 80:
                    first.append(line)
        print("MODEL records :", models)
        print("ATOM records  :", atoms)
        print()
        print("--- REMARK lines of the first pose (up to 80) ---")
        for l in first:
            print(l)
        print()
        print("--- most common REMARK openings, with counts ---")
        for k, v in prefixes.most_common(30):
            print("%8d  %s" % (v, k))
        break
