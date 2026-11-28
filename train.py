"""Regenerate frozen model parameters, held-out evaluation, and ROC figure."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, mean_squared_error,
                             roc_auc_score, roc_curve, r2_score)
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

from intel import features, threshold

ROOT = Path(__file__).resolve().parent
def read(name):
    with (ROOT / "data" / name).open() as f:
        return list(csv.DictReader(f))


def main():
    rows = read("intel_history.csv")
    X = np.array([features(r) for r in rows])
    y = np.array([int(r["accurate"]) for r in rows])
    a,b = train_test_split(np.arange(len(y)), test_size=.25, stratify=y, random_state=17)
    scale = StandardScaler().fit(X[a])
    model = LogisticRegression().fit(scale.transform(X[a]), y[a])
    probs = model.predict_proba(scale.transform(X[b]))[:,1]
    mlp = MLPClassifier(hidden_layer_sizes=(8,), solver="lbfgs", alpha=2,
                        max_iter=1200, random_state=17).fit(scale.transform(X[a]), y[a])
    alt = mlp.predict_proba(scale.transform(X[b]))[:,1]
    thresholds = np.array([threshold(rows[i]["claim"]) for i in b])
    decisions = probs >= thresholds
    posts = read("ping_calibration.csv")
    inputs = [[float(r["distance"]),float(r["foliage"])] for r in posts]
    target = [float(r["strength_dbm"]) for r in posts]
    xa,xb,ya,yb=train_test_split(inputs,target,test_size=.25,random_state=17)
    reg=LinearRegression().fit(xa,ya)
    pred=reg.predict(xb)
    rmse=mean_squared_error(yb,pred)**.5
    frozen=dict(center=scale.mean_.tolist(),scale=scale.scale_.tolist(),
                coef=model.coef_[0].tolist(),bias=model.intercept_[0],
                radio=[reg.intercept_,*reg.coef_],sigma=rmse)
    (ROOT/"model.json").write_text(json.dumps(frozen,indent=2))
    fig,ax=plt.subplots(figsize=(4.6,3.1),layout="constrained")
    for p,label,color in [(probs,"Logistic","#006a70"),(alt,"MLP","#c35d16")]:
        f,t,_=roc_curve(y[b],p)
        ax.plot(f,t,label=f"{label}  {roc_auc_score(y[b],p):.3f}",color=color)
    ax.plot([0,1],[0,1],"--",color="gray",linewidth=.8)
    ax.set(xlabel="False positive rate",ylabel="True positive rate",title="Held-out report reliability")
    ax.legend(loc="lower right")
    fig.savefig(ROOT/"roc.png",dpi=145)
    print(len(a),len(b),confusion_matrix(y[b], decisions),confusion_matrix(y[b],probs>=.5),
          accuracy_score(y[b],probs>=.5),roc_auc_score(y[b],probs),roc_auc_score(y[b],alt),
          rmse,r2_score(yb,pred),frozen["radio"])

if __name__=="__main__":
    main()
