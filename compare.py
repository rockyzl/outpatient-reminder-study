"""Exploratory follow-up. All exported records are day-level aggregates or fictional."""
from replay import (ROOT, X, load, design, predict, quality, pick, json, sys,
                    np, pd, HistGradientBoostingClassifier)
from collections import defaultdict
from bisect import bisect_left, bisect_right
from math import sqrt
import hashlib
more=['recency','last_miss','seen14','miss14','unknown']
methods=['lead','history','boost','recent']
def feature_table(raw,z,lag=3):
    d=pd.DataFrame(dict(who=raw.PatientId,day=pd.to_datetime(raw.AppointmentDay.str[:10]),
        booked=pd.to_datetime(raw.ScheduledDay.str[:10]),y=raw['No-show'].eq('Yes').astype(int)))
    history=defaultdict(lambda:([],[]))
    for who,day,miss in d[d.day>=d.booked].groupby(['who','day']).y.min().reset_index().itertuples(index=False,name=None):
        days,ys=history[who]
        days.append(day.toordinal());ys.append(miss)
    f=[]
    for who,day in zip(z.who,z.day):
        days,ys=history[who];now=day.toordinal()
        i=bisect_right(days,now-lag)
        j=bisect_left(days,now-14,0,i)
        f.append([i,sum(ys[:i]),(sum(ys[:i])+1)/(i+4),min(now-days[i-1],60) if i else 61,
             ys[i-1] if i else -1,i-j,sum(ys[j:i]),int(i==0)])
    a=z.copy()
    a[['seen','missed','rate']+more]=pd.DataFrame(f,index=z.index)
    if lag==3:assert np.array_equal(a[X].values,z[X].values)
    return a
def fit(a):
    a=a.sort_values(['day','tie'])
    m=HistGradientBoostingClassifier(max_iter=75,max_leaf_nodes=9,min_samples_leaf=70,
              learning_rate=.075,l2_regularization=2.,random_state=42,early_stopping=False)
    return m.fit(a[X+more],a.y)
def batches(train,test):
    assert train.day.max()+pd.Timedelta(days=3)<=test.day.min()
    m=fit(train)
    t=predict(train,test)
    t['recent']=m.predict_proba(t[X+more])[:,1]
    assert np.array_equal(fit(train.iloc[::-1]).predict_proba(t[X+more])[:,1],t.recent)
    return m,t
def snapshot(group,k):
    new=group[group.seen.eq(0)];old=group[group.seen.gt(0)]
    reserve=round(k*len(new)/len(group))
    p=new.y.mean()
    record=dict(date=str(group.day.iloc[0].date()),slots=k,total=len(group),absent=int(group.y.sum()),
               unknown=len(new),miss_unknown=int(new.y.sum()),reserve=reserve,
               random_mean=reserve*p,random_variance=reserve*p*(1-p)*(len(new)-reserve)/(len(new)-1))
    for mode in ('free','quota'):
        part={}
        for method in methods:
            g=pick(group,method,k) if mode=='free' else pd.concat((pick(new,method,reserve),pick(old,method,k-reserve)))
            assert len(g)==k==g.who.nunique()
            subset=g[g.seen.eq(0)]
            if mode=='quota':assert len(subset)==reserve
            part[method]=dict(hits=int(g.y.sum()),unknown=len(subset),unknown_hits=int(subset.y.sum()))
        record[mode]=part
    return record
def combine(rows):
    return {k:(combine([d[k] for d in rows]) if isinstance(v,dict) else sum(d[k] for d in rows))
              for k,v in rows[0].items() if k!='date'}
def compare(a,k):
    daily=[snapshot(g,k) for _,g in a.groupby('day')]
    total=combine(daily)
    return dict(daily=daily,total=total)
def check_shape(raw):
    assert hashlib.sha256((ROOT/'PLAN.md').read_bytes()).hexdigest()==(ROOT/'plan.sha256').read_text().split()[0]
    z,_=design(raw);a=feature_table(raw,z)
    changed=raw.copy();mask=changed.AppointmentDay.str[:10]>'2016-05-30'
    changed.loc[mask,'No-show']=changed.loc[mask,'No-show'].map({'Yes':'No','No':'Yes'})
    b=feature_table(changed,design(changed)[0])
    assert a.loc[a.day<='2016-06-02',X+more].equals(b.loc[b.day<='2016-06-02',X+more])
    _,v=batches(a[a.day<='2016-05-17'],a[a.day.between('2016-05-20','2016-05-25')])
    m,t=batches(a[a.day<='2016-05-25'],a[a.day.between('2016-05-30','2016-06-08')])
    frozen=json.loads((ROOT/'measured.json').read_text())
    extra=json.loads((ROOT/'followup.json').read_text())
    result=dict(checks=dict(changed_labels_no_feature_change=True,reversed_training_order_same=True),
        validation=compare(v,100)['total'],quality={key:quality(t,key) for key in ('boost','recent')},
        capacity={str(k):compare(t,k) for k in (50,100,200)})
    assert result['quality']['boost']==frozen['metrics']
    for k,g in result['capacity'].items():
        for i,day in enumerate(g['daily']):
            orig=frozen['capacity'][k]['daily'][i]
            assert orig['date']==day['date'] and all(day['free'][j]['hits']==orig[j] for j in methods[:-1])
            assert all(day['quota'][j]['hits']==extra['capacity'][k]['daily'][i][j]['hits'] for j in ('boost','history'))
    lagged=feature_table(raw,z,lag=7).loc[t.index].copy()
    lagged['recent']=m.predict_proba(lagged[X+more])[:,1]
    result['lag7']=dict(unknown=int(lagged.seen.eq(0).sum()),quality=quality(lagged,'recent'),
        hits=sum(int(pick(g,'recent',100).y.sum()) for _,g in lagged.groupby('day')))
    # Fictional Thursday profiles, identical counts to the original example. D-3 is included.
    samples=[]
    for wait,days in [(40,[(18,0),(12,0),(6,0)]),(7,[(18,0),(12,1),(6,1)]),(20,[])]:
        count=len(days);miss=sum(y for _,y in days)
        samples.append(dict(day=pd.Timestamp('2016-06-02'),longest=wait,shortest=wait,visits=1,dow=3,
          seen=count,missed=miss,rate=(miss+1)/(count+4),recency=days[-1][0] if count else 61,
          last_miss=days[-1][1] if count else -1,seen14=sum(n<=14 for n,y in days),
          miss14=sum(y for n,y in days if n<=14),unknown=int(not count)))
    f=predict(a[a.day<='2016-05-25'],pd.DataFrame(samples))
    f['recent']=m.predict_proba(f[X+more])[:,1]
    result['fiction']=f[['longest','rate','boost','recent']].round(6).to_dict('records')
    return result
if __name__=='__main__':
    r=check_shape(load(sys.argv[1] if len(sys.argv)>1 else None))
    (ROOT/'comparison.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n')
    print(r['quality'],r['lag7'],r['fiction'])
    for k,g in [('validation',r['validation'])]+[(k,c['total']) for k,c in r['capacity'].items()]:
        print(k,[(name,[x['hits'] for x in g[name].values()]) for name in ('free','quota')],g['free']['recent']['unknown'],[x['unknown_hits'] for x in g['quota'].values()],g['random_mean'],sqrt(g['random_variance']))
