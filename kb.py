"""Propositional constraints, bounded model feasibility, and proof-producing queries."""
from sim import MP,SIZE,manhattan,neighbours
from rules import Logic

CELLS={(r,c) for r in range(1,SIZE+1) for c in range(1,SIZE+1)}
def band(d):
    return {0:"FOUND",1:"STRONG",2:"WEAK"}.get(d,"NONE")


def feasible(safe,mines,clauses,files):
    """Choose at most five mines to hit all positive clauses; pad to three."""
    available=CELLS-safe
    if not mines<=available or len(mines)>5:
        return False
    def search(chosen):
        if not files-chosen:
            return False
        todo=[c & available for c in clauses if not c & chosen]
        if not todo:
            # Reserve one of the possible file cells; all other unknowns are free.
            reserve=0 if files & safe else 1
            return len(available)-reserve>=3
        smallest=min(todo,key=len)
        return len(chosen)<5 and any(search(chosen|{c}) for c in sorted(smallest))
    return search(mines)


def resolve_unit(clause,negative):
    """Resolve a positive file disjunction with the negative unit for one cell."""
    assert negative in clause
    return clause-{negative}


class KB:
    def __init__(self):
        self.logic=Logic()
        self.safe={MP,*neighbours(MP)}
        self.mines=set()
        self.files=set(CELLS)
        self.visited=set()
        self.clauses=[]
        self.resolution=""
        for c in self.safe:
            self.logic.add(("Safe",c),"start guarantee")
        for c in CELLS:
            for n in neighbours(c):
                self.logic.add(("Adj",c,n),"grid adjacency")

    def tell(self,p):
        pos=p["pos"]
        if not p["agent_alive"]:
            return
        if p["has_file"]:
            self.logic.add(("Carrying",),"pickup observed")
        if pos in self.visited:
            return
        self.visited.add(pos)
        L=self.logic
        L.add(("Visited",pos),"survived entry")
        L.add(("Shaking" if p["tremor"] else "Quiet",pos),"tremor percept")
        if p["tremor"]:
            self.clauses.append(set(neighbours(pos)))
        if not p["has_file"]:
            sig=p["signal"]
            L.add(("Signal",pos,sig),"file sensor before pickup")
            for c in CELLS:
                if band(manhattan(c,pos))!=sig:
                    L.add(("Incompatible",pos,sig,c),"distance band or occupied cell")
        if p["last_result"]=="FOUND_FILE":
            self.files={pos}
            L.add(("File",pos),"pickup observed")
        L.forward()
        self.safe.update(f[1] for f in L.facts["Safe"])
        self.files.difference_update(f[1] for f in L.facts["Eliminated"])
        for cl in self.clauses:
            remaining=cl-self.safe
            if len(remaining)==1:
                x=next(iter(remaining))
                for obs in self.visited:
                    if set(neighbours(obs))==cl:
                        L.add(("OnlyPossibleNeighbour",obs,x),f"all alternatives {sorted(cl-{x})} proven safe")
        L.forward()
        self.mines.update(f[1] for f in L.facts["Mine"])
        self.files-=self.mines
        for c in sorted(CELLS-self.safe-self.mines):
            if not feasible(self.safe,self.mines|{c},self.clauses,self.files):
                self.safe.add(c)
                L.add(("Safe",c),f"assuming Mine{c} yields zero legal models under logged observations and mine count [3,5]")
            elif not feasible(self.safe|{c},self.mines,self.clauses,self.files):
                self.mines.add(c)
                L.add(("Mine",c),f"assuming Safe{c} yields zero legal models under logged observations and mine count [3,5]")
        for c in sorted(self.files):
            if not feasible(self.safe|{c},self.mines,self.clauses,{c}):
                self.files.remove(c)
                L.add(("Eliminated",c),"assuming file at cell yields zero legal models")
        if len(self.files)==1 and not p["has_file"]:
            target=next(iter(self.files))
            if not self.resolution:
                clause=set(CELLS)
                steps=[]
                for c in sorted(CELLS-{target}):
                    proof=L.backward(("Eliminated",c))
                    if not proof:
                        proof=L.backward(("Mine",c))
                    steps.append(f"resolve ~File{c} using {proof}")
                    clause=resolve_unit(clause,c)
                assert clause=={target}
                self.resolution="ExactlyOneFile positive clause: "+"; ".join(steps)+f"; remaining unit File{target}"
            L.add(("File",target),"unit resolution from candidate exclusions")
            self.safe.add(target)
        L.forward()
