"""Practice runner with a JSON Lines proof trace and an optional belief-map replay."""
import argparse
import json
from pathlib import Path
from sim import Sim, SIZE
from agent import play

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("map",choices=["map_A","map_B"])
    parser.add_argument("--log",type=Path,default=Path("trace.log"))
    parser.add_argument("--turn",type=int,help="Print the belief grid before this action (1-based)")
    args=parser.parse_args()
    sim=Sim.practice(args.map)
    with args.log.open("w",encoding="utf8") as out:
        play(sim,out)
    print(sim.summary())
    if args.turn:
        records=[json.loads(s) for s in args.log.read_text().splitlines()][:-1]
        if not 1<=args.turn<=len(records):
            parser.error(f"turn must be 1 through {len(records)}")
        rec=records[args.turn-1]
        print("File belief in percent, north at top. M = proven mine, @ = current cell.")
        for r in range(SIZE,0,-1):
            line=[]
            for c in range(1,SIZE+1):
                key=f"{r},{c}"
                mark="M" if [r,c] in rec["mines"] else "."
                if key in rec["file_beliefs"]:
                    mark=f"{100*rec['file_beliefs'][key]:.1f}"
                line.append("@" if [r,c]==rec["percept"]["pos"] else mark)
            print(f"{r} | "+" ".join(f"{item:>5}" for item in line))
        print("Plan",rec["plan"],"Proof",rec["proof"])

if __name__=="__main__":
    main()
