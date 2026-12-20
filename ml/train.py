"""Train on synthetic benign aggregate events; evaluate on disjoint synthetic holdout."""
import json
from pathlib import Path
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_score, recall_score, f1_score, confusion_matrix, roc_auc_score
from datetime import datetime, timedelta, timezone
rng=np.random.default_rng(42)
features=['failed_logins','unique_ports','requests','bytes_kb','off_hours']
def make(n, attack=False):
    rows=[]
    for i in range(n):
        k=rng.choice(['Brute force','Port scan','Unusual transfer','Unusual login']) if attack else 'Normal'
        x=[int(rng.poisson(1.4)),int(rng.integers(1,9)),int(rng.integers(5,100)),int(rng.integers(20,1600)),int(rng.random()<.14)]
        if k=='Brute force': x[0]=int(rng.integers(10,70));x[2]=int(rng.integers(100,420))
        if k=='Port scan': x[1]=int(rng.integers(18,95));x[2]=int(rng.integers(90,400))
        if k=='Unusual transfer': x[3]=int(rng.integers(2200,20000))
        if k=='Unusual login': x[0]=int(rng.integers(3,15));x[4]=1
        rows.append((x,k))
    return rows
normal=make(1400)
rng=np.random.default_rng(43)
validation=make(350)+make(70,True); rng.shuffle(validation)
rng=np.random.default_rng(44)
test=make(700)+make(140,True); rng.shuffle(test)
X=np.array([x for x,_ in normal])
valX=np.array([x for x,_ in validation]); valy=np.array([int(k!='Normal') for _,k in validation])
testX=np.array([x for x,_ in test]); labels=np.array([int(k!='Normal') for _,k in test])
model=IsolationForest(n_estimators=40,max_samples=128,contamination=.06,random_state=42).fit(X)
def tune(scores, labels):
    # Select only on validation; ties favor the higher threshold.
    candidates=np.unique(scores)
    return float(max(candidates,key=lambda t:(f1_score(labels,scores>=t,zero_division=0),t)))
def measure(y,s,t):
    pred=s>=t; tn,fp,fn,tp=map(int,confusion_matrix(y,pred,labels=[0,1]).ravel())
    return dict(precision=float(precision_score(y,pred,zero_division=0)),recall=float(recall_score(y,pred,zero_division=0)),f1=float(f1_score(y,pred,zero_division=0)),auc=float(roc_auc_score(y,s)),tn=tn,fp=fp,fn=fn,tp=tp,n=len(y),threshold=float(t))
val_scores=-model.score_samples(valX); scores=-model.score_samples(testX)
threshold=tune(val_scores,valy)
# Baseline: maximum absolute standardized deviation, fitted on benign training only.
mean=X.mean(axis=0); std=X.std(axis=0); std=np.where(std>0,std,1)
def baseline(x): return np.max(np.abs((x-mean)/std),axis=1)
base_val=baseline(valX); base_test=baseline(testX); base_threshold=tune(base_val,valy)
metrics=dict(**measure(labels,scores,threshold),training=len(normal),validation=len(validation),validation_f1=measure(valy,val_scores,threshold)['f1'],original_threshold=float(-model.offset_))
baseline_metrics=measure(labels,base_test,base_threshold)
trees=[]
for estimator in model.estimators_:
    t=estimator.tree_;trees.append([[int(t.children_left[i]),int(t.children_right[i]),int(t.feature[i]),float(t.threshold[i]),int(t.n_node_samples[i])] for i in range(t.node_count)])
date=datetime(2026,12,19,23,59,tzinfo=timezone.utc)
rows=[dict(id=f'EVT-{10000+i}',timestamp=(date-timedelta(minutes=int(rng.integers(0,1440*7)))).isoformat(),source=f'192.0.2.{int(rng.integers(1,90))}',host=str(rng.choice(['auth-gateway','api-prod','web-edge','data-proxy'])),label=k,features=x,reference_score=round(float(s),8),baseline_reference_score=round(float(b),8)) for i,((x,k),s,b) in enumerate(zip(test,scores,base_test))]
out=Path(__file__).resolve().parents[1]/'public'
(out/'model.json').write_text(json.dumps(dict(max_samples=128,features=features,trees=trees,metrics=metrics,baseline=dict(mean=mean.tolist(),std=std.tolist(),metrics=baseline_metrics,validation_f1=measure(valy,base_val,base_threshold)['f1'])),separators=(',',':')))
(out/'sample.json').write_text(json.dumps(rows,separators=(',',':')))
print(json.dumps(dict(isolation_forest=metrics,statistical_baseline=baseline_metrics),indent=2))
