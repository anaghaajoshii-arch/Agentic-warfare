# Intel reliability and file localization

**Decision.** Use a logistic classifier to weight live reports and a linear radio model to rank file candidates. Only board rules and percepts can certify safety. Runtime loads frozen coefficients from `model.json`.

**Reliability experiment.** The historical target is report accuracy (1 = true). A stratified 450/150 train/test split uses seed 17. Standardization is fit on training data only. Inputs are age, corroborations, report signal, and indicators for source and claim. Report ID and location are excluded. Logistic regression achieved **ROC AUC 0.802**, accuracy **73.3%**, precision **70.4%** and recall **78.1%** at 0.50. An eight-hidden-unit MLP on the same split scored **0.770 AUC**. We ship logistic regression for its held-out ranking and small, inspectable parameter file.

![ROC curves for the two classifiers](roc.png)

| Decision rule | True negatives | False positives | False negatives | True positives |
|---|---:|---:|---:|---:|
| Logistic, 0.50 | 53 | 24 | 16 | 57 |
| Logistic, claim-specific threshold | 31 | 46 | 17 | 56 |

**Cost-based trust.** Accept a report when its accuracy estimate exceeds FP cost / (FP cost + FN cost). For CLEAR we use 50/51 = 0.980 (dangerous false clear versus a one-action detour). For MINE we use 1/51 = 0.020 (detour versus a missed hazard). For FILE we use 1/31 = 0.032 (one-step investigation versus losing the file). These explicit one-step proxy costs approximate downstream consequences. Passing the threshold admits a report as soft evidence. Its confidence still determines its influence, and conflicting hard evidence drops it. The second matrix measures these admission decisions, whose objective differs from raw accuracy.

**Localization.** On 150 calibration samples, fitted strength in dBm = −28.78 − 6.60 × distance − 10.69 × foliage. The separate 50-sample test achieved **RMSE 3.00 dBm and R² 0.976**. At runtime, score each possible file cell against all five posts, combining Euclidean and Manhattan distance likelihoods because calibration gives only scalar distances. Normalize across sensor-consistent cells, temper the radio evidence, and use the result in exploration. The displayed beliefs and hazard estimates are planning heuristics. Hidden-map performance is unmeasured.
