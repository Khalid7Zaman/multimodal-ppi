import tarfile, csv, collections, os, multiprocessing

SRC  = "/data/public/ppi_data/ppi_docked001"
LIST = "/home/zaman/Projects/ppi-data/docking_sample/docked001_filelist.txt"
OUT  = "/home/zaman/Projects/ppi-data/phase_c/docking_layout_census.csv"
WORKERS = 16
SCAN = 60

def one(archive):
    path = os.path.join(SRC, archive)
    mb = os.path.getsize(path) / 1048576
    try:
        with tarfile.open(path, "r|gz") as tar:
            for i, m in enumerate(tar, 1):
                if m.name.endswith("dock.pdb"):
                    return (archive, "%.0f" % mb, "full", "%.0f" % (m.size / 1048576), i)
                if "run_example" in m.name:
                    return (archive, "%.0f" % mb, "example", "", i)
                if i >= SCAN:
                    return (archive, "%.0f" % mb, "unclear", "", i)
        return (archive, "%.0f" % mb, "unclear", "", 0)
    except Exception as e:
        return (archive, "%.0f" % mb, "error", str(e)[:60], 0)

if __name__ == "__main__":
    names = [l.strip() for l in open(LIST) if l.strip().endswith(".tar.gz")]
    print("archives to classify :", len(names), flush=True)
    done = 0
    results = []
    with multiprocessing.Pool(WORKERS) as pool:
        for res in pool.imap_unordered(one, names, chunksize=4):
            results.append(res)
            done += 1
            if done % 200 == 0:
                print("  %d classified" % done, flush=True)

    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["archive", "archive_MB", "layout", "dock_pdb_MB", "members_scanned"])
        for r in sorted(results):
            w.writerow(r)

    kinds = collections.Counter(r[2] for r in results)
    gb = collections.Counter()
    for r in results:
        gb[r[2]] += float(r[1]) / 1024
    print()
    for k in sorted(kinds):
        print("%-9s : %5d archives, %8.1f GB" % (k, kinds[k], gb[k]))
    print()
    print("by leading character of the name:")
    table = collections.defaultdict(collections.Counter)
    for r in results:
        table[r[0][0]][r[2]] += 1
    for c in sorted(table):
        row = table[c]
        print("   %s : %s" % (c, "  ".join("%s %d" % (k, row[k]) for k in sorted(row))))
    print()
    print("written :", OUT)
