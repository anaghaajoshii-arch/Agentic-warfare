"""Soft game priors. Uses only the public CSV interface at runtime."""
import csv
import json
import math
from pathlib import Path


def features(r):
    return [float(r[k]) for k in ("age_hrs","corroborations","signal")] + [
        float(r["source"] == s) for s in ("DRONE","INFORMANT","SIGINT","SATELLITE")
    ] + [float(r["claim"] == s) for s in ("MINE","CLEAR","FILE")]


def threshold(claim):
    # False acceptance / false rejection costs (a one-step detour proxy).
    costs = {"CLEAR": (50, 1), "MINE": (1, 50), "FILE": (1, 30)}
    fp,fn = costs[claim]
    return fp / (fp + fn)


class Intel:
    def __init__(self,sim):
        model=json.loads(Path(__file__).with_name("model.json").read_text())
        def rows(name):
            with open(sim.map_path(name)) as f:
                return list(csv.DictReader(f))
        self.reports=[]
        for r in rows("intel_live.csv"):
            z=model["bias"]+sum(w*(x-m)/s for w,x,m,s in zip(
                model["coef"],features(r),model["center"],model["scale"]))
            p=1/(1+math.exp(-z))
            self.reports.append((r["report_id"],(int(r["row"]),int(r["col"])),r["claim"],p))
        self.posts=rows("listening_posts.csv")
        self.radio=model["radio"]
        self.sigma=model["sigma"]

    def beliefs(self,kb):
        # Geometry in the calibration CSV is unspecified. Marginalize two metrics.
        logs={}
        bias,slope,fol=self.radio
        for r,c in kb.files:
            errors=[0.,0.]
            for p in self.posts:
                dr,dc=abs(r-int(p["row"])),abs(c-int(p["col"]))
                for j,d in enumerate((math.hypot(dr,dc),dr+dc)):
                    error=float(p["strength_dbm"])-(bias+slope*d+fol*float(p["foliage"]))
                    errors[j]+=(error/self.sigma)**2
            a,b=[-v/2 for v in errors]
            peak=max(a,b)
            logs[r,c]=.65*(peak+math.log(math.exp(a-peak)+math.exp(b-peak)))
        risks={}
        dropped=[]
        for name,cell,claim,p in self.reports:
            if ((claim=="MINE" and cell in kb.safe) or (claim=="CLEAR" and cell in kb.mines)
                    or (claim=="FILE" and cell not in kb.files)):
                dropped.append(name)
                continue
            if p < threshold(claim):
                continue
            if claim=="FILE" and cell in logs:
                logs[cell]+=math.log(max(.1,p)/max(.05,1-p)*8)
            elif claim in ("MINE","CLEAR"):
                risks.setdefault(cell,[]).append(p if claim=="MINE" else 1-p)
        peak=max(logs.values(),default=0)
        weights={c:math.exp(max(-60,v-peak)) for c,v in logs.items()}
        total=sum(weights.values())
        return {c:w/total for c,w in weights.items()},risks,dropped
