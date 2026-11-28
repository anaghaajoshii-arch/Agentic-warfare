"""Independent black-box regression tests. Generated truth is used only by the harness."""
import io
import json
import random
import tempfile
from collections import Counter
from pathlib import Path
from time import perf_counter

from agent import play
from kb import CELLS
from sim import Sim,MP,neighbours


def check(sim,truth):
    out=io.StringIO()
    start=perf_counter()
    p=play(sim,out)
    elapsed=perf_counter()-start
    rows=[json.loads(s) for s in out.getvalue().splitlines()][:-1]
    hazards=set(map(tuple,truth["mines"]))
    file=tuple(truth["file"])
    for row in rows:
        assert not set(map(tuple,row["safe"])) & hazards
        assert set(map(tuple,row["mines"])) <= hazards
        assert file in set(map(tuple,row["file_candidates"]))
        assert row["proof"]
        assert row["percept"]["last_result"] not in ("BLOCKED","BAD_ACTION","NO_FILE","NOT_AT_MP")
    return p["last_result"],sum(r["plan"]["mode"]=="risk crossing" for r in rows),elapsed


def main():
    base=Path(__file__).resolve().parent
    for mapname in ("map_A","map_B"):
        truth=json.loads((base/"maps"/(mapname+".json")).read_text())
        result,risk,elapsed=check(Sim.practice(mapname),truth)
        assert result=="EXTRACTED" and risk==0
        print(mapname,result,risk,round(elapsed,3))
    rng=random.Random(1701)
    pool=sorted(CELLS-{MP,*neighbours(MP)})
    counts=Counter()
    jumps=0
    worst=0
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        # Stress with unrelated practice intel and no radio posts on alternate maps.
        for i in range(30):
            mines=rng.sample(pool,rng.randint(3,5))
            f=rng.choice(sorted(CELLS-set(mines)-{MP,*neighbours(MP)}))
            truth={"mines":mines,"file":f}
            path=root/"generated.json"
            path.write_text(json.dumps(truth))
            for name in ("intel_live","listening_posts"):
                src=(base/"maps/map_A"/(name+".csv")).read_text()
                (root/(name+".csv")).write_text(src if i%2 else src.splitlines()[0]+"\n")
            result,risk,elapsed=check(Sim(path,root,base/"data"),truth)
            counts[result]+=1
            jumps+=risk
            worst=max(worst,elapsed)
    print("Synthetic stress test",dict(counts),"risk entries",jumps,"slowest seconds",round(worst,3))

if __name__=="__main__":
    main()
