# Operation Dead Drop

Find the file on an unknown 8×8 board, collect it automatically on entry, then return to (1,1) and EXTRACT within 100 actions. Input comes from the simulator's public API and the map's CSVs. The practice maps and simulator are included in the folder layout expected by the original runner.

## Run from an extracted ZIP

Open a terminal in the folder containing `agent.py`. The competition agent, demo, and checks use the Python standard library. Tested with Python 3.12. For Windows, substitute `py` if needed.

```sh
python run_practice.py map_A --trace
python run_practice.py map_B --trace
python demo.py map_B --log replay.log --turn 20
python check.py
```

The official entry point is `agent.run(sim)`. Each call resets its knowledge. The included `trace.log` is a complete Map B run, one JSON object per action plus the terminal percept. The demo command generates a separate replay and prints the selected turn's belief grid. For optional retraining, install the dependencies in `requirements-training.txt` and run `python train.py` to regenerate the coefficients and ROC. See `ml_report.md` for metrics and thresholds.

## Agent and environment (PEAS)

| Component | Definition |
|---|---|
| Performance | Hidden-map mean: 25 extraction + 8 survival + 7 × remaining/100 on successful extraction. The full rubric adds inference, ML, engineering and viva. |
| Environment | Single-agent, partially observable, deterministic transitions and local sensors, static board, sequential decisions, discrete cells/actions and a finite budget. Pre-mission intel is noisy. |
| Actuators | MOVE one cell N/E/S/W; EXTRACT at home while carrying. North increases row. |
| Sensors | Position, orthogonal-neighbour tremor, file-distance signal, action result, alive/carrying flags, remaining actions and termination. Live reports and listening posts initialize soft beliefs. |

## What the agent proves

For each cell x, M(x) and F(x) are propositional variables. Exactly one F is true (at least one plus pairwise exclusion); 3–5 M are true; F(x) implies ¬M(x). The three start-zone cells are safe. Tremor(y) is equivalent to the disjunction of M(x) for orthogonal neighbours x. Before pickup, STRONG and WEAK restrict F to the distance-1 and distance-2 rings respectively. NONE eliminates distances 0–2 since entering the file would have collected it. After pickup, NONE carries no location evidence.

* **TELL and forward ASK.** `kb.py` records observations and `rules.py` unifies ground cells against variable Horn clauses. Forward chaining reaches a fixed point. Examples: Quiet(y) ∧ Adj(y,x) ⇒ Safe(x); Signal(y,s) ∧ Incompatible(y,s,x) ⇒ Eliminated(x); Shaking(y) ∧ OnlyPossibleNeighbour(y,x) ⇒ Mine(x).
* **Model checking.** Each positive tremor clause must contain a mine. Branch on a cell of the smallest unsatisfied clause, stop above five mines and reserve a possible file cell. Once clauses are hit, check capacity to reach three mines. A counterfactual with zero legal assignments proves its opposite. This avoids enumerating 128-symbol truth tables.
* **Backward ASK and resolution.** A goal-directed query unifies the goal with fresh rule heads and recursively proves the premises. `Safe` justifies entry and `Retrievable` combines carrying with a BFS home path. To prove a unique file, resolve the at-least-one-file clause with each proved negative file unit. The trace includes actual premises for each eliminated literal.
* **Example from Map B.** At turn 19, NONE at (7,3) eliminates (8,2). At turn 20, WEAK at (8,3) selects distance 2. Intersecting that ring with all previous observations leaves only (8,1). The remaining positive file unit also proves the cell mine-free. A safe route may still require a detour.
* **Movement.** BFS supplies shortest safe paths. Score reachable unvisited destinations by their probability of pickup, expected signal discrimination (one minus the sum of squared outcome masses), proximity to the file distribution, and travel length. Fifteen percent uniform mass in the exploration weights reduces overconfidence. Return along a shortest path through visited cells.
* **If proof runs out.** Evaluate reachable boundary cells that can be either safe or mined. Estimate exposure from unsatisfied tremor clauses and accepted intel, then balance estimated loss, pickup, information and path length. Log the risk explicitly. The policy may lose on a forced guess. If the component is sealed by proved mines, preserve survival.

## Verified behavior

| Map | Extracted alive | Actions used | Remaining | Risk entries | Mission points / 40 |
|---|---|---:|---:|---:|---:|
| A | Yes | 15 | 85 | 0 | 38.95 |
| B | Yes | 35 | 65 | 0 | 37.55 |

`check.py` additionally generates 30 fixed-seed layouts. It checks every logged safe/mine assertion against test-only truth, file-candidate consistency, nonempty action justifications and invalid actions. Alternate layouts have empty intel or intel from an unrelated board. These stress cases do not replicate the organisers' hidden distribution.

## Team roles and three-minute demo

Replace the role labels with the four teammates' names and actual contributions before submission.

| Suggested owner | Demonstrate or explain |
|---|---|
| Logic 1 | Percepts, propositional constraints, model search and counterfactual safety |
| Logic 2 | Unification, chaining, resolution proof and BFS return |
| ML 1 | Label, split, classifier, ROC and cost-based trust |
| ML 2 / integration | Radio localization, belief replay, risk decision and practice results |

**0:00–0:35** Run Map A. Point to actions remaining and explain why every entry was proved safe. **0:35–1:35** Replay Map B turn 20. Compare the tiny remaining candidate set with the longer route home. Open the corresponding trace line and identify a sensor premise. **1:35–2:25** Show the ROC and the regression result. Explain why a very confident radio estimate can rank a cell but cannot prove a move safe. **2:25–3:00** Show the return and EXTRACT, and explain the risk policy when safe exploration is exhausted.

**Viva practice.** Why does a positive tremor usually fail to identify a mine? It proves a disjunction; one remaining possible neighbour or an inconsistent countermodel is needed to identify an individual mine. Why can two classifiers with similar accuracy lead to different moves? False-clear and false-mine costs differ, and a planner also uses graded confidence, geometry and hard constraints.

The supplied briefing jumps from printed page 4 to 6. This project implements the ML requirements visible in the scoring rubric and the starter README. Confirm any additional page-5 or on-site instructions with the organisers.
