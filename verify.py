"""Check event-time features against a second daily snapshot implementation."""
from replay import *
from collections import defaultdict
from datetime import timedelta
import csv
def audit(raw):
    events=defaultdict(list)
    for p,key,b,d,y in raw[COLS].itertuples(index=False,name=None):
        dt=pd.Timestamp(d[:10])
        lag=(dt-pd.Timestamp(b[:10])).days
        if lag>=0: events[dt].append((p,key,lag,int(y=='Yes')))
    ref=[]
    history=defaultdict(list)
    for dt in sorted(events):
        visits=defaultdict(list)
        pool=defaultdict(list)
        for p,key,lag,y in events[dt]:
            visits[p].append(y)
            if lag>=2: pool[p].append((lag,key,y))
        for p,group in pool.items():
            prior=[v for s,v in history[p] if s<dt-timedelta(days=2)]
            waits,keys,miss=zip(*group)
            ref.append(dict(who=p,day=dt,longest=max(waits),shortest=min(waits),visits=len(group),
                first=min(keys),seen=len(prior),missed=sum(prior),rate=(sum(prior)+1)/(len(prior)+4),
                dow=dt.weekday(),y=int(all(miss)),tie=hashlib.sha256(min(keys).encode()).hexdigest()))
        for p,miss in visits.items(): history[p].append((dt,int(all(miss))))
    a=pd.DataFrame(ref).astype({"dow":"int32"})
    b,_=design(raw)
    def ordered(v):return v[a.columns].sort_values(['day','who']).reset_index(drop=True)
    pd.testing.assert_frame_equal(ordered(a),ordered(b),check_exact=True)
    freeze=pd.Timestamp('2016-06-02')
    raw2=raw.copy(); mask=raw2.AppointmentDay.str[:10]>'2016-05-30'
    raw2.loc[mask,'No-show']=raw2.loc[mask,'No-show'].map({'Yes':'No','No':'Yes'})
    alt,_=design(raw2)
    assert ordered(b[b.day<=freeze])[X].equals(ordered(alt[alt.day<=freeze])[X])
    res=json.loads((ROOT/'measured.json').read_text())
    assert res==run(raw)
    m=res['model']
    t=predict(a[a.day<='2016-05-25'],a[a.day.between('2016-05-30','2016-06-08')])
    # A second fit on a calendar-ordered copy changes the order within dates.
    # The library uses seeded row subsampling for early stopping. Audit its sensitivity separately.
    reordered={str(k):evaluate(t,k,m)['counts'] for k in (50,100,200)}
    a=a.set_index(['who','day']).loc[pd.MultiIndex.from_frame(b[['who','day']])].reset_index()
    t=predict(a[a.day<='2016-05-25'],a[a.day.between('2016-05-30','2016-06-08')])
    # Compare sorting strategies by overlap. Audit secondary capacity changes and zero-history allocation.
    report=[]
    for k in (50,100,200):
        sums=defaultdict(int)
        for day,g in t.groupby('day'):
            rows=g.to_dict('records')
            def top(fields):
                order=sorted(rows,key=lambda x:tuple(-x[key] for key in fields)+(x['tie'],))
                return {r['who']:r for r in order[:k]}
            h=top(['rate','longest']); model=top([m]); w=top(['longest'])
            truth=next(i for i in res['capacity'][str(k)]['daily'] if i['date']==str(day.date()))
            for method,s in [('history',h),(m,model),('lead',w)]:
                hits=sum(x['y'] for x in s.values())
                assert len(s)==k and hits==truth[method],(k,day,method,hits,truth[method])
                sums[method]+=hits
                sums[method+'_unseen']+=sum(x['seen']==0 for x in s.values())
            overlap=set(h)&set(model)
            sums['shared']+=len(overlap)
            sums['days_model_won']+=int(truth[m]>truth['history'])
            sums['shared_hits']+=sum(h[p]['y'] for p in overlap)
            sums['diff_slots']+=k-len(overlap)
            sums['history_only_hits']+=sum(h[p]['y'] for p in set(h)-overlap)
            sums['model_only_hits']+=sum(model[p]['y'] for p in set(model)-overlap)
        report.append({'k':k,**sums})
    return dict(alternate_order=reordered,rows_checked=len(a),exact_replay=True,unknown_outcomes_invariant=True,overlap=report)
if __name__=='__main__':
    r=audit(load(sys.argv[1] if len(sys.argv)>1 else None))
    (ROOT/'verified.json').write_text(json.dumps(r,indent=2)+'\n')
    print(r)
