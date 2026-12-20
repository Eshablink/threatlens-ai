"""Offline public benchmark, separate from the synthetic demo schema.
Usage: python ml/benchmark_kdd.py /path/to/kddcup.data_10_percent.gz
Dataset: Stolfo et al. (1999), UCI KDD Cup 1999, DOI 10.24432/C51C7N.
Never generate or substitute results if the supplied dataset is missing.
"""
import argparse, csv, gzip, hashlib, json
from pathlib import Path
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_recall_curve, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from sklearn.model_selection import train_test_split

def threshold_from_validation(y, scores):
    p,r,t=precision_recall_curve(y,scores)
    f=np.divide(2*p[:-1]*r[:-1],p[:-1]+r[:-1],out=np.zeros_like(t),where=(p[:-1]+r[:-1])>0)
    return float(t[np.flatnonzero(f==np.max(f))[-1]])

def metrics(y,s,t):
    pred=s>=t
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return dict(precision=precision_score(y,pred,zero_division=0),recall=recall_score(y,pred,zero_division=0),f1=f1_score(y,pred,zero_division=0),roc_auc=roc_auc_score(y,s),threshold=t,tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp))

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('file',type=Path);ap.add_argument('--output',type=Path,default=Path('kdd-results.json'));a=ap.parse_args()
    if not a.file.is_file(): ap.error('A genuine KDD Cup 1999 labeled dataset file is required.')
    # Ignore three categorical fields. Group by the actual numeric model vector
    # before splitting to avoid duplicate vector leakage; discard conflicts.
    unique={};conflicts=set();total=0
    opener=gzip.open if a.file.suffix=='.gz' else open
    with opener(a.file,'rt',newline='') as f:
        for line in csv.reader(f):
            if len(line)!=42: raise ValueError('Expected 41 features and 1 label per KDD record')
            vector=tuple(float(v) for i,v in enumerate(line[:41]) if i not in (1,2,3))
            if not np.all(np.isfinite(vector)) or min(vector)<0: raise ValueError('Invalid numeric feature vector')
            y=int(line[-1].strip().rstrip('.')!='normal');total+=1
            if vector in unique and unique[vector]!=y: conflicts.add(vector)
            unique[vector]=y
    for x in conflicts: unique.pop(x,None)
    X=np.log1p(np.array(list(unique))); y=np.array(list(unique.values()))
    train,hold,ytrain,yhold=train_test_split(X,y,test_size=.4,stratify=y,random_state=42)
    val,test,yval,ytest=train_test_split(hold,yhold,test_size=.5,stratify=yhold,random_state=43)
    rng=np.random.default_rng(42);benign=train[ytrain==0]
    if len(benign)>10000: benign=benign[rng.choice(len(benign),10000,replace=False)]
    forest=IsolationForest(n_estimators=40,max_samples=128,random_state=42).fit(benign)
    mean=benign.mean(0);sd=benign.std(0);sd=np.where(sd>0,sd,1)
    baseline=lambda z:np.max(np.abs((z-mean)/sd),axis=1)
    methods={'isolation_forest':lambda z:-forest.score_samples(z),'max_abs_z_score':baseline}
    out=dict(dataset='KDD Cup 1999',source='https://archive.ics.uci.edu/dataset/130/kdd',doi='10.24432/C51C7N',input_sha256=hashlib.sha256(a.file.read_bytes()).hexdigest(),raw_rows=total,unique_numeric_vectors=len(unique),conflicting_vectors_removed=len(conflicts),training_benign=len(benign),validation=len(val),test=len(test),test_anomalies=int(ytest.sum()),features='38 numeric features, log1p; no categorical fields',models={})
    for name,fn in methods.items(): out['models'][name]=metrics(ytest,fn(test),threshold_from_validation(yval,fn(val)))
    a.output.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__': main()
