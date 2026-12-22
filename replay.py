"""Offline operations benchmark. Never exports a patient or appointment key."""
import os
for name in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[name]='1'
import hashlib, io, sys, json, zipfile, urllib.request
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
ROOT=Path(__file__).resolve().parent
URL='https://www.kaggle.com/api/v1/datasets/download/joniarroba/noshowappointments'
HASH='9132d3e7d0246617df9041d3764f20ad6f08e7b0d9f0997fa254fc5e52eda27d'
COLS=['PatientId','AppointmentID','ScheduledDay','AppointmentDay','No-show']
X=['longest','shortest','visits','dow','seen','missed','rate']
def load(path=None):
    src=path or io.BytesIO(urllib.request.urlopen(URL,timeout=60).read())
    with zipfile.ZipFile(src) as z: csv=z.read('KaggleV2-May-2016.csv')
    if hashlib.sha256(csv).hexdigest()!=HASH: raise ValueError('Unexpected source revision')
    return pd.read_csv(io.BytesIO(csv),usecols=COLS,dtype=str)
def design(raw):
    if raw[COLS].isna().any().any() or raw.AppointmentID.duplicated().any(): raise ValueError('incomplete or duplicate records')
    if not set(raw['No-show']).issubset({'Yes','No'}): raise ValueError('unexpected attendance code')
    d=pd.DataFrame(dict(who=raw.PatientId,key=raw.AppointmentID,
        day=pd.to_datetime(raw.AppointmentDay.str[:10]),booked=pd.to_datetime(raw.ScheduledDay.str[:10]),
        y=raw['No-show'].eq('Yes').astype(int)))
    d['gap']=(d.day-d.booked).dt.days
    ok=d[d.gap>=0]
    eligible=ok[ok.gap>=2]
    # One staff contact per person per service date. All visits must be missed.
    targets=eligible.groupby(['who','day'],as_index=False).agg(longest=('gap','max'),
        shortest=('gap','min'),visits=('key','size'),first=('key','min'),y=('y','min'))
    # Prior finalized visit days, including short-notice bookings.
    hist=ok.groupby(['who','day'],as_index=False).agg(miss=('y','min'))
    hist['seen']=hist.groupby('who').cumcount()+1
    hist['missed']=hist.groupby('who').miss.cumsum()
    hist['available']=hist.day+pd.Timedelta(days=3)
    z=pd.merge_asof(targets.sort_values('day'),hist[['who','available','seen','missed']].sort_values('available'),
        by='who',left_on='day',right_on='available',direction='backward')
    z[['seen','missed']]=z[['seen','missed']].fillna(0).astype(int)
    z['rate']=(z.missed+1)/(z.seen+4)
    z['dow']=z.day.dt.weekday
    z['tie']=z['first'].map(lambda a:hashlib.sha256(a.encode()).hexdigest())
    stats=dict(rows=len(d),bad_dates=len(d)-len(ok),late=len(ok)-len(eligible),eligible_rows=len(eligible),patient_days=len(z))
    return z,stats
def predict(train,future):
    assert train.day.max()+pd.Timedelta(days=3)<=future.day.min()
    out=future.copy()
    for name,m in [('logistic',make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=750))),
        ('boost',HistGradientBoostingClassifier(max_iter=75,max_leaf_nodes=9,min_samples_leaf=70,learning_rate=.075,l2_regularization=2.,random_state=42))]:
        m.fit(train[X],train.y)
        out[name]=m.predict_proba(future[X])[:,1]
    return out
def pick(g,method,k):
    fields={'history':['rate','longest'],'lead':['longest']}.get(method,[method])
    return g.sort_values(fields+['tie'],ascending=[False]*len(fields)+[True]).head(k)
def evaluate(z,k,m):
    daily=[]
    for day,g in z.groupby('day'):
        n=min(k,len(g));a=dict(date=str(day.date()),eligible=len(g),misses=int(g.y.sum()),slots=n,
          random=n*g.y.mean(),repeat=int((g.visits>1).sum()))
        for name in ['lead','history',m]:
            a[name]=int(pick(g,name,k).y.sum())
        daily.append(a)
    s=pd.DataFrame(daily).drop(columns='date').sum()
    return dict(n=int(s.eligible),misses=int(s.misses),slots=int(s.slots),multi_visit=int(s['repeat']),
      expected_random=round(s['random'],2),counts={name:int(s[name]) for name in ['lead','history',m]},
      precision=round(s[m]/s.slots,5),recall=round(s[m]/s.misses,5) if s.misses else None,daily=daily)
def quality(z,m):
    return {key:round(float(f(z.y,z[m])),6) for key,f in [('auc',roc_auc_score),('ap',average_precision_score),('brier',brier_score_loss)]}
def run(raw):
    z,stats=design(raw)
    train=z[z.day<='2016-05-17']; val=z[z.day.between('2016-05-20','2016-05-25')]
    refit=z[z.day<='2016-05-25']; test=z[z.day.between('2016-05-30','2016-06-08')]
    v=predict(train,val)
    validation={m:dict(hits=evaluate(v,100,m)['counts'][m],**quality(v,m)) for m in ['logistic','boost']}
    m=max(validation,key=lambda x:validation[x]['hits'])
    t=predict(refit,test)
    assert list(t.day.unique())==list(sorted(set(t.day))) and len(t.day.unique())==8
    cap={str(k):evaluate(t,k,m) for k in (50,100,200)}
    checks={'no_prior':t[t.seen==0],'known':t[t.seen>0],'multi_dates':t[t.day.isin(t.loc[t.visits>1,'day'])]}
    slices={k:evaluate(v,100,m) for k,v in checks.items()}
    return dict(source=HASH,funnel=stats,split={name:dict(n=len(a),days=int(a.day.nunique()),start=str(a.day.min().date()),end=str(a.day.max().date())) for name,a in zip(['train','val','refit','test'],[train,val,refit,test])},
        validation=validation,model=m,metrics=quality(t,m),capacity=cap,slices=slices)
if __name__=='__main__':
    out=run(load(sys.argv[1] if len(sys.argv)>1 else None))
    path=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'replay-results.json'
    path.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    print({k:v for k,v in out.items() if k not in ('capacity','slices')})
    for k,v in {**out['capacity'],**out['slices']}.items():print(k,{a:b for a,b in v.items() if a!='daily'})
    print([(d['date'],d['lead'],d['history'],d[out['model']]) for d in out['capacity']['100']['daily']])
