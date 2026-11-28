"""Positive Horn rules over ground cells. Explicit negatives have predicate names."""
from collections import defaultdict
from itertools import count

RULES = [
    (("Safe","?x"), (("Visited","?x"),)),
    (("Safe","?x"), (("Quiet","?y"),("Adj","?y","?x"))),
    (("Safe","?x"), (("File","?x"),)),
    (("Mine","?x"), (("Shaking","?y"),("OnlyPossibleNeighbour","?y","?x"))),
    (("Eliminated","?x"), (("Signal","?y","?s"),("Incompatible","?y","?s","?x"))),
    (("Eliminated","?x"), (("Mine","?x"),)),
    (("Retrievable",), (("Carrying",),("HomePath",))),
]


def var(x):
    return isinstance(x,str) and x.startswith("?")


def resolve(x,sub):
    while var(x) and x in sub:
        x=sub[x]
    return x


def unify(a,b,sub):
    if len(a)!=len(b):
        return None
    out=sub.copy()
    for left,right in zip(a,b):
        x,y=resolve(left,out),resolve(right,out)
        if x==y:
            continue
        if var(x):
            out[x]=y
        elif var(y):
            out[y]=x
        else:
            return None
    return out


class Logic:
    def __init__(self):
        self.facts=defaultdict(dict)
        self.serial=count()

    def add(self,fact,reason):
        group=self.facts[fact[0]]
        if fact in group:
            return False
        group[fact]=reason
        return True

    def matches(self,goal,env):
        pattern=tuple(resolve(x,env) for x in goal)
        group=self.facts[goal[0]]
        if not any(map(var,pattern)):
            if pattern in group:
                yield env,pattern
            return
        for fact in group:
            sub=unify(pattern,fact,env)
            if sub is not None:
                yield sub,fact

    def forward(self):
        changed=True
        while changed:
            changed=False
            for head,body in RULES:
                states=[({},())]
                for goal in body:
                    states=[(sub,used+(fact,)) for env,used in states
                            for sub,fact in self.matches(goal,env)]
                for env,used in states:
                    fact=tuple(resolve(x,env) for x in head)
                    changed |= self.add(fact,used)

    def backward(self,query):
        # Expand intensional goals via fresh Horn clauses. Leaves are ground evidence.
        def solve(goal,env):
            for sub,fact in self.matches(goal,env):
                reason=self.facts[fact[0]][fact]
                if isinstance(reason,str):
                    yield sub,f"{fact} [{reason}]"
            for head,body in RULES:
                if head[0]!=goal[0]:
                    continue
                tag=str(next(self.serial))
                def fresh(atom):
                    return tuple(x+tag if var(x) else x for x in atom)
                env2=unify(goal,fresh(head),env)
                if env2 is None:
                    continue
                states=[(env2,[])]
                for term in body:
                    states=[(s,proofs+[p]) for e,proofs in states for s,p in solve(fresh(term),e)]
                for e,proofs in states:
                    grounded=tuple(resolve(x,e) for x in goal)
                    yield e,f"{grounded} <= "+ " & ".join(proofs)
        return next((p for _,p in solve(query,{})),None)
