"""Competition entry point. All map-specific inputs come through the public API."""
from collections import deque
import json

from sim import MP, DIRS, neighbours, manhattan
from kb import KB, band
from intel import Intel


def paths(start,allowed):
    routes={start:[]}
    queue=deque([start])
    while queue:
        cell=queue.popleft()
        for nxt in neighbours(cell):
            if nxt in allowed and nxt not in routes:
                routes[nxt]=routes[cell]+[nxt]
                queue.append(nxt)
    return routes


def information(cell,weights):
    groups={}
    for candidate,p in weights.items():
        s=band(manhattan(cell,candidate))
        groups[s]=groups.get(s,0)+p
    return max(0.,1-sum(p*p for p in groups.values()))


def decide(kb,p,weights,reports):
    pos=p["pos"]
    if p["has_file"]:
        route=paths(pos,kb.visited)[MP]
        kb.logic.add(("HomePath",),"BFS connected through survived cells to MP")
        why=kb.logic.backward(("Retrievable",))
        if route:
            why += " AND next step: "+kb.logic.backward(("Safe",route[0]))
        return (route[0] if route else None),why,{"mode":"return","target":MP}
    routes=paths(pos,kb.safe)
    # Mix in uniform mass to preserve exploration when radio estimates are sharp.
    search_weights={c:.85*w+.15/len(weights) for c,w in weights.items()}
    options=[]
    for c,path in routes.items():
        if c in kb.visited:
            continue
        gain=information(c,search_weights)
        distance=sum(prob*manhattan(c,f) for f,prob in weights.items())
        utility=(3*weights.get(c,0)+gain+1.2/(1+distance)**1.3+.012)/(len(path)**.72)
        options.append((utility,c,path,gain))
    if options:
        score,goal,path,gain=max(options)
        return path[0],kb.logic.backward(("Safe",path[0])),dict(
            mode="safe exploration",target=goal,utility=score,split_gain=gain)
    # A boundary crossing is considered only after exhausting safe exploration.
    choices=[]
    for origin,path in routes.items():
        for c in neighbours(origin):
            if c in kb.safe or c in kb.mines:
                continue
            bounds=[1/len(cl-kb.safe) for cl in kb.clauses if c in cl and not cl & kb.mines]
            hazard=max([.065,*bounds])
            if c in reports:
                hazard=(hazard+sum(reports[c]))/(1+len(reports[c]))
            length=len(path)+1
            objective=50*hazard+length-5*information(c,weights)-30*weights.get(c,0)
            choices.append((objective,c,path+[c],hazard))
    if choices:
        cost,goal,path,hazard=min(choices)
        proof=kb.logic.backward(("Safe",path[0])) if len(path)>1 else (
            "Safe query failed; no reachable unvisited safe cell. Mine and safe assumptions both admit models.")
        return path[0],proof,dict(mode="risk approach" if len(path)>1 else "risk crossing",
                                  target=goal,estimated_risk=hazard,heuristic_cost=cost)
    # Sealed component: preserve survival for the remaining budget.
    c=next(n for n in neighbours(pos) if n in routes)
    return c,kb.logic.backward(("Safe",c)),dict(mode="sealed component",target=c)


def play(sim,log=None):
    intel=Intel(sim)
    kb=KB()
    p=sim.reset()
    resolution_seen=False
    while True:
        kb.tell(p)
        if p["mission_over"]:
            if log:
                print(json.dumps({"terminal":p}),file=log)
            return p
        weights,reports,dropped=intel.beliefs(kb)
        nxt,proof,plan=decide(kb,p,weights,reports)
        if nxt is None:
            action=("EXTRACT",)
        else:
            dr=nxt[0]-p["pos"][0]
            dc=nxt[1]-p["pos"][1]
            action=("MOVE",next(k for k,v in DIRS.items() if v==(dr,dc)))
        if log:
            row=dict(percept=p,tell=["Visited", "Shaking" if p["tremor"] else "Quiet",
                                     "Carrying" if p["has_file"] else p["signal"]],
                     safe=sorted(kb.safe),mines=sorted(kb.mines),file_candidates=sorted(kb.files),
                     dropped_reports=dropped,ask="Retrievable" if p["has_file"] else f"Safe{nxt}",
                     proof=proof,plan=plan,action=action,
                     file_beliefs={f"{r},{c}":round(w,5) for (r,c),w in sorted(weights.items())})
            if kb.resolution and not resolution_seen:
                row["resolution"]=kb.resolution
                resolution_seen=True
            print(json.dumps(row),file=log)
        p=sim.step(action)


def run(sim):
    return play(sim)
