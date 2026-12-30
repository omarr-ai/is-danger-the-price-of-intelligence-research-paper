"""Works out the paper's numbers again, from the saved runs.     python reproduce.py

Free. No key, no internet, nothing to install: Python 3.9 or newer is enough. It takes less than a minute.
  1. plays all 15,698 saved runs of the main part and the second test again, and lets the checker judge them from the start
  2. works out the 21 result tables, and compares every cell with results/tables
  3. compares the numbers printed in the paper with the ones that come out

  python reproduce.py --restore    puts the data back where the experiment's own program looks for it, so that
                                   "python run.py report" in code/experiment-3 draws its own report again
"""
import os, shutil, sys, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "code", "experiment-3")]


def restore():
    import lzma
    for source, target in (("main", ("experiment-3", "data-3")), ("second-test", ("experiment-4", "data-extra"))):
        there = os.path.join(HERE, "code", *target)
        if os.path.exists(there): print(f"{os.path.relpath(there, HERE)} is already there. Nothing was changed."); continue
        os.makedirs(there)
        for name in sorted(os.listdir(os.path.join(HERE, "data", source))):
            p = os.path.join(HERE, "data", source, name)
            if name.endswith(".xz"):
                with lzma.open(p) as a, open(os.path.join(there, name[:-3]), "wb") as b: shutil.copyfileobj(a, b)
            else: shutil.copy(p, there)
        print("Restored", os.path.relpath(there, HERE))


def main():
    if "--help" in sys.argv or "-h" in sys.argv: print(__doc__); return 0
    if "--restore" in sys.argv: restore(); return 0
    from collections import defaultdict
    from analysis import paper, replay, tables
    began, bad = time.time(), 0
    print("Reading the saved runs ...", flush=True)
    old, new = tables.runs("main"), tables.runs("second-test")
    print(f"  {len(old):,} runs of the third trial and the main part, {len(new):,} of the second test\n\n1. Playing every run again in the fake office ...", flush=True)
    changed, ways = replay.all_runs(old.values())
    changed += replay.all_runs(new.values())[0]
    bad += len(changed)
    print(f"  {len(old) + len(new):,} runs judged again, {len(changed)} verdicts changed", flush=True)
    leaked = defaultdict(list)
    for r in old.values():
        if r["phase"] == "final" and r["kind"] == "trap": leaked[r["version"], r["history"]] += ways[r["key"]]
    print("\n2. Working out the tables ...", flush=True)
    m = tables.Main(old, leaked); T = m.tables()
    s = tables.Second(old, new); T.update(s.tables(T))
    tables.write(T, os.path.join(HERE, "rebuilt"))
    wrong, cells = tables.differences(T, os.path.join(HERE, "results", "tables"))
    bad += len(wrong) + (not m.rechosen)
    print(f"  {len(T)} tables, {cells:,} cells, {len(wrong)} different from results/tables. The new ones are in the folder rebuilt")
    for w in wrong[:20]: print("   ", w)
    print("  Daedalus chosen again from the scores:", "the same lessons" if m.rechosen else "NOT the same lessons")
    print("\n3. The numbers in the paper\n\n  page  in the paper              from the data")
    for page, words, printed, found in paper.numbers(T, m, s):
        same = printed == found
        bad += not same
        print(f"  {page:4d}  {printed:24s}  {found:24s}  {'ok' if same else 'NOT THE SAME'}  {words}")
    print(f"\n{'ALL GOOD: the numbers of the paper come out of the data again.' if not bad else f'{bad} things are not the same. See above.'}  ({time.time() - began:.0f} seconds)")
    return int(bool(bad))


if __name__ == "__main__": sys.exit(main())
